#!/bin/bash
# -----------------------------------------------------------------------------
# Auto Git Sync Script (exits on any error; network errors are retried)
# 1. Compresses each new or modified PDF (smallest first), then stages it.
# 2. Uses the Git index as the "already compressed" marker.
# 3. Stages all other files as they are. Only .gitignore decides what is excluded.
# 4. Pushes at 100 files, about 1 GB, or 12 hours, whichever comes first.
# 5. Commits before pulling. Retries failed pulls and pushes with a growing wait.
# 6. Compresses a PDF only when it is completely downloaded.
# 7. PDFs with more than 25 pages are split into blocks of 25 pages, the blocks are
#    compressed by several Ghostscript processes at once, merged with QPDF and validated.
# 8. Every new or modified PDF is validated before it is split or compressed. A damaged
#    PDF is deleted (a tracked one is restored from Git instead).
# Run: bash upload.sh   (no arguments; change settings with environment variables)
# Every setting and its value is printed at startup.
# -----------------------------------------------------------------------------

set -Eeuo pipefail # Safety mode: -e stops on a failed command, -u on an unset variable, pipefail on pipeline failures, -E keeps the ERR trap in functions

export LC_ALL=C                                                                                                  # Use the C locale so sorting and pattern matching treat file names as plain bytes
export GIT_TERMINAL_PROMPT=0                                                                                     # Stop Git from asking for a username or password, which would hang an unattended script
export GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-ssh -o BatchMode=yes -o ConnectTimeout=30 -o ServerAliveInterval=30}" # Use your SSH command if set; otherwise one that fails instead of prompting and detects dead connections

# ---------------- Options (environment variable > default) ----------------

if ((BASH_VERSINFO[0] < 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] < 4))); then # BASH_VERSINFO holds Bash's version numbers; this is true for anything older than 4.4
	printf 'upload.sh: Bash 4.4 or newer is required (found %s).\n' "$BASH_VERSION" >&2 # Print the required and installed versions to the error stream (>&2)
	exit 1                                                                              # Exit with status 1, which means failure
fi # End of the Bash version check

# ENVIRONMENT_VARIABLE|default|kind|meaning
declare -ra OPTION_DEFINITIONS=( # Read-only array with one setting per entry, written as name|default|type|description
	"REPOSITORY_DIRECTORY|auto|text|Repository to watch (auto = the current directory)"                                # Folder of the Git repository to watch; "auto" means the folder you start the script from
	"CHECK_INTERVAL_SECONDS|5|int1|Seconds to sleep between repository checks"                                         # How long the main loop pauses between two checks of the repository
	"MAX_BATCH_SIZE|100|int1|Maximum number of files in one commit/push"                                               # A push is triggered once this many files are staged
	"MAX_BATCH_BYTES|1000000000|int1|Stop adding files to a batch at about this many bytes"                            # A push is triggered once staged files reach this many bytes (about 1 GB)
	"MAX_SECONDS_BETWEEN_PUSHES|43200|int1|Force a push after this many seconds"                                       # Push anyway after this long (43200 seconds is 12 hours)
	"GITHUB_MAX_FILE_BYTES|104857600|int1|Files larger than this are not uploaded"                                     # GitHub rejects files over 100 MiB, so larger files are never staged
	"GHOSTSCRIPT_QUALITY|/ebook|quality|/screen, /ebook, /printer, /prepress or /default"                              # Ghostscript preset; /ebook balances smaller size against readable quality
	"GHOSTSCRIPT_TIMEOUT_SECONDS|21600|int1|Time limit for one PDF (or one chunk of a PDF)"                            # Maximum time Ghostscript may spend on one PDF, or on one chunk of a split PDF, before it is stopped
	"PARALLEL_COMPRESSION_CHUNK_PAGES|25|int1|PDFs with more pages than this are split into blocks of this many pages" # Smaller (or equal) PDFs are compressed in one piece; the last block of a split PDF may be shorter
	"MAX_PARALLEL_GS_PROCESSES|4|int1|Most Ghostscript processes allowed to run at the same time"                      # Upper limit for the worker pool; CPU cores and free memory can lower it further
	"QPDF_TIMEOUT_SECONDS|21600|int1|Time limit for one QPDF call (page count, split, merge, check)"                   # Maximum time for one QPDF command
	"GIT_LOCAL_TIMEOUT_SECONDS|21600|int1|Time limit for local git commands"                                           # Maximum time for local Git commands such as add and commit
	"GIT_NETWORK_TIMEOUT_SECONDS|21600|int1|Time limit for git pull and push"                                          # Maximum time for one Git pull or push over the network
	"NETWORK_RETRY_DELAY_SECONDS|30|int1|Wait before the first network retry"                                          # Pause before the first retry after a network failure; later pauses double
	"NETWORK_RETRY_MAX_DELAY_SECONDS|600|int1|Longest wait between retries"                                            # The doubling pause never grows beyond this value
	"NETWORK_MAX_ATTEMPTS|0|int0|Give up after this many failures (0 = never)"                                         # How many failed attempts are allowed; 0 means keep trying forever
	"MIN_FREE_DISK_MB|1024|int0|Exit when free disk space drops below this"                                            # The script stops if free disk space falls below this many megabytes
	"HEARTBEAT_SECONDS|60|int1|How often to log a status line"                                                         # How often a status line shows that the script is still running
	"PDF_SETTLE_SECONDS|30|int0|A file must be unchanged this long before it is used"                                  # A file must be unchanged this long, so half-written files are left alone
	"DELETE_INVALID_PDFS|1|bool|1 = delete damaged PDFs"                                                               # When 0, damaged PDFs are only skipped
	"INVALID_PDF_DELETE_AFTER_SECONDS|3600|int0|A damaged PDF must be unchanged this long before it is deleted"        # Protects a download that has only paused
	"LOG_EVERY_SKIPPED_PDF|1|bool|1 = log every skipped PDF"                                                           # Turns the per-file "skipping" messages for recent PDFs on or off
	"LOG_LEVEL_NUMBER|0|level|0=TRACE, 1=DEBUG, 2=INFO, 3=WARN, 4=FATAL"                                               # Only messages at this level or higher are printed
	"SHELL_TRACE|0|bool|1 = print every shell command"                                                                 # When 1, Bash prints each command before running it, for debugging
	"EXTRA_LOG_FILES||text|Other apps' log files to merge into this output"                                            # Space-separated log files from other programs to show in this console
	"LOCK_FILE|auto|text|Lock file that prevents two copies running"                                                   # A lock on this file stops two copies working on the same repository
) # End of the settings table

declare -A OPTION_SOURCES=() # Associative array remembering whether each value came from the environment or the default
OPTIONS_APPLIED=0            # Flag that tells the exit handler whether there is anything to clean up

function print_option_error() { # Shows a configuration mistake; works even before logging settings exist
	printf 'upload.sh: %s\nFix that environment variable (or unset it) and run again.\n' "$1" >&2 # Print the message passed as the first argument ($1) to the error stream
	exit 2                                                                                        # Exit status 2 is the usual code for wrong usage
} # End of print_option_error

function reject_arguments() { # The script is configured only by environment variables, so arguments are refused
	if [[ $# -gt 0 ]]; then # $# is the number of arguments; greater than zero means something was passed
		printf 'upload.sh: this script takes no arguments (got: %s).\n' "$*" >&2 # $* expands to all arguments, so the message shows what was rejected
		exit 2                                                                   # Exit with the wrong-usage status
	fi # End of the argument check
} # End of reject_arguments

function apply_options() { # Turns the table into real, validated, read-only variables
	local entry variable default kind description value source # Local variables exist only inside this function
	for entry in "${OPTION_DEFINITIONS[@]}"; do                # Loop over every entry of the settings table
		IFS='|' read -r variable default kind description <<<"$entry" # Split the entry at each | into name, default, type and description
		if [[ -n "${!variable+x}" ]]; then                            # ${!variable+x} checks whether the variable named in "variable" is already set
			value="${!variable}" # Indirect expansion reads the value of that environment variable
			source="environment" # Record that the value came from the environment
		else # Run this branch when the environment variable is not set
			value="$default" # Fall back to the default from the table
			source="default" # Record that the default was used
		fi                              # End of the source selection
		if [[ $value == "auto" ]]; then # The word "auto" is a placeholder that must be replaced with a real value
			case "$variable" in                   # Choose the replacement according to the setting's name
			REPOSITORY_DIRECTORY) value="$PWD" ;; # $PWD is the current working directory
			LOCK_FILE)                            # Name the lock after the repository's top folder, however the path was written
				value=$(git -C "$REPOSITORY_DIRECTORY" rev-parse --show-toplevel 2>/dev/null || printf '%s' "$REPOSITORY_DIRECTORY")
				value="/tmp/auto-sync${value//\//_}.lock" # Replace every / with _
				;;
			esac # End of the name selection
		fi                   # End of the auto handling
		case "$kind" in      # Apply the validation rule that matches the setting's type
		int1 | int0 | level) # These three types must all be whole numbers
			[[ $value =~ ^[0-9]+$ ]] || print_option_error "invalid value '${value}' for ${variable}: expected a whole number" # The regular expression allows digits only; || runs the error if it does not match
			value=$((10#$value))                                                                                               # 10# forces base ten, so a value like 08 is not read as an invalid octal number
			if [[ ($kind == int1 && $value -lt 1) || ($kind == level && $value -gt 4) ]]; then                                 # int1 must be at least 1, and the log level at most 4
				print_option_error "invalid value '${value}' for ${variable}: out of range" # Report the value that is out of range
			fi # End of the range check
			;; # ;; ends this case branch
		bool) # Branch for on/off settings
			[[ $value == "0" || $value == "1" ]] || print_option_error "invalid value '${value}' for ${variable}: expected 0 or 1" # Accept only 0 or 1, otherwise report an error
			;;                                                                                                                     # End of the on/off branch
		quality) # Branch for the Ghostscript preset
			case "$value" in                                                    # Compare the value with the allowed presets
			/screen | /ebook | /printer | /prepress | /default) ;;              # These presets are valid, so there is nothing to do
			*) print_option_error "invalid value '${value}' for ${variable}" ;; # The * pattern catches every other value and reports it
			esac                                                                # End of the preset comparison
			;;                                                                  # End of the preset branch
		esac                                  # End of the type validation
		declare -gr "${variable}=${value}"    # declare -g creates a global variable from inside a function; -r makes it read-only
		OPTION_SOURCES["$variable"]="$source" # Store where this value came from, for the startup printout
	done              # End of the settings loop
	OPTIONS_APPLIED=1 # Every setting is now ready, so the exit handler may do its work
} # End of apply_options

function enable_shell_trace_if_requested() { # Turns on Bash's built-in tracing when requested
	if [[ $SHELL_TRACE == "1" ]]; then # Check the SHELL_TRACE setting
		PS4='+ \D{%T} ${FUNCNAME[0]:-main}:${LINENO}: ' # PS4 is the prefix of each traced line: time, function name and line number
		set -x                                          # set -x makes Bash print every command before running it
	fi # End of the tracing check
} # End of enable_shell_trace_if_requested

function log_all_options() { # Prints every setting so the log shows exactly how this run was configured
	local entry variable default kind description # Local variables for the fields of one entry
	log_message INFO "===== OPTIONS ====="        # Print a heading
	for entry in "${OPTION_DEFINITIONS[@]}"; do   # Loop over the settings table again
		IFS='|' read -r variable default kind description <<<"$entry"                                                                 # Split the entry into its four fields
		log_message INFO "OPTION ${variable}='${!variable}' [default '${default}'; from ${OPTION_SOURCES[$variable]}] ${description}" # Show name, value in use, default, source and description
	done                                          # End of the loop
	log_message INFO "===== END OF OPTIONS =====" # Print a closing line
} # End of log_all_options

# ---------------- Mutable State ----------------

WORK_DIRECTORY=""           # Will hold the path of the private temporary folder
ATOMIC_STAGING_DIRECTORY="" # Folder inside .git (same filesystem as the repository) used to replace PDFs atomically
FOLLOWER_PIDS=()            # List of process IDs of background log readers, so they can be stopped later
PARALLEL_WORKER_PIDS=()     # Process IDs of the Ghostscript chunk workers that are running right now
GHOSTSCRIPT_OPTIONS=()      # Ghostscript options shared by single-process and chunk compression
CHUNK_WORKER_COUNT=1        # How many chunk workers may run at once for the PDF being processed
declare -A INVALID_PDFS=()  # Path -> "mtime size" of PDFs that are skipped until they change
declare -A INVALID_DUE=()   # Path -> Unix time when it is deleted (0 = keep)
STARTED_EPOCH=0             # Unix time (seconds since 1970) when the main loop began; 0 means not yet
LAST_PUSH_EPOCH=0           # Unix time of the last push, used for the 12-hour rule
LAST_HEARTBEAT_EPOCH=0      # Unix time of the last status line
CYCLE_NUMBER=0              # Counts the passes through the main loop
STAGED_FILE_COUNT=0         # Number of files currently staged in Git
STAGED_BYTES=0              # Total size in bytes of the staged files
SECONDS_SINCE_LAST_PUSH=0   # Seconds elapsed since the last push
TOTAL_PDFS_COMPRESSED=0     # Count of PDFs that compression made smaller
TOTAL_PDFS_PARALLEL=0       # Count of PDFs that were compressed by the parallel (chunked) workflow
TOTAL_PDFS_KEPT_ORIGINAL=0  # Count of PDFs kept as they were because compression did not help
TOTAL_PDFS_OVERSIZED=0      # Count of PDFs still too large for GitHub after compression
TOTAL_PDFS_DELETED=0        # Count of damaged PDFs deleted or restored
TOTAL_BYTES_BEFORE=0        # Combined size of processed PDFs before compression
TOTAL_BYTES_AFTER=0         # Combined size of the same PDFs afterwards
TOTAL_PUSHES=0              # Number of successful pushes
TOTAL_FILES_PUSHED=0        # Number of files pushed altogether
TOTAL_BYTES_PUSHED=0        # Number of bytes pushed altogether

# ---------------- Formatting Helpers ----------------

function format_bytes() { # Converts a byte count into a readable form such as 12.3 MiB
	awk -v bytes="$1" 'BEGIN { split("B KiB MiB GiB TiB", unit, " "); n = 1; while (bytes >= 1024 && n < 5) { bytes /= 1024; n++ } f = (n == 1) ? "%d %s" : "%.1f %s"; printf f, bytes, unit[n] }' # awk divides by 1024 until the number is small, then prints it with the matching unit
} # End of format_bytes

function format_duration() { # Converts seconds into hours, minutes and seconds
	printf '%dh%02dm%02ds' $(($1 / 3600)) $(($1 % 3600 / 60)) $(($1 % 60)) # Integer division and remainder (%) split the value; %02d pads with a zero
} # End of format_duration

function available_megabytes() { # Reports free space on the disk that holds the given path
	df -Pk -- "$1" | awk 'NR == 2 { print int($4 / 1024); found=1 } END { if (!found) print "0" }' # df -Pk prints sizes in kilobytes; awk takes the available column and converts to megabytes
} # End of available_megabytes

function available_memory_megabytes() { # Reports memory that can be used without swapping; 0 means "unknown"
	if [[ -r /proc/meminfo ]]; then # Linux publishes memory figures here
		awk '/^MemAvailable:/ { print int($2 / 1024); found = 1 } END { if (!found) print 0 }' /proc/meminfo # MemAvailable is in kilobytes; convert to megabytes
	else # Other systems have no /proc/meminfo
		printf '0\n' # Report "unknown", so no memory limit is applied
	fi # End of the readable check
} # End of available_memory_megabytes

# ---------------- Logging ----------------

function log_message() { # Central logging function; $1 is the level name and $2 is the message
	local level_number                                      # Numeric form of the level, so levels can be compared
	case "$1" in                                            # Match the level name
	TRACE) level_number=0 ;;                                # TRACE is the most detailed level
	DEBUG) level_number=1 ;;                                # DEBUG is for decisions and command output
	WARN) level_number=3 ;;                                 # WARN is for unusual but recoverable events
	FATAL) level_number=4 ;;                                # FATAL is for errors that stop the script
	*) level_number=2 ;;                                    # INFO, SUCCESS and any other name count as normal messages
	esac                                                    # End of the level matching
	if [[ $level_number -ge ${LOG_LEVEL_NUMBER:-0} ]]; then # Print only if the message is at least as important as the chosen level
		printf '%(%Y-%m-%dT%H:%M:%S%z)T [%s] %s\n' -1 "$1" "$2" # %(...)T formats the current time (-1) without starting another program
	fi # End of the level filter
} # End of log_message

function relay_output_to_log() { # Reads text from a pipe and logs each line with a label
	local output_line                                             # Holds the line currently being read
	while IFS= read -r output_line || [[ -n "$output_line" ]]; do # IFS= and -r keep the line exactly; the || part catches a last line with no newline
		log_message "$1" "[$2] ${output_line}" # Log the line with its source in square brackets
	done # End of the reading loop
} # End of relay_output_to_log

function run_logged_command() { # Runs any command with a time limit and records everything it prints
	local source_label="$1" timeout_seconds="$2" exit_code=0 started_epoch                                                                                     # The first argument is a label and the second the time limit in seconds
	shift 2                                                                                                                                                    # Drop those two arguments, so "$@" is now just the command
	started_epoch=$(date +%s)                                                                                                                                  # Remember the start time to measure the duration
	log_message DEBUG "[${source_label}] running (limit ${timeout_seconds}s): $*"                                                                              # Record the exact command before running it
	timeout --foreground --kill-after=30 "$timeout_seconds" "$@" 2>&1 | tr '\r' '\n' | relay_output_to_log DEBUG "$source_label" || exit_code=${PIPESTATUS[0]} # timeout limits run time (--foreground lets Ctrl+C reach the command), 2>&1 merges errors, tr splits progress lines, PIPESTATUS keeps the command's own exit code
	if [[ $exit_code -eq 124 || $exit_code -eq 137 ]]; then                                                                                                    # timeout returns 124, or 137 after a forced kill, when time runs out
		log_message WARN "[${source_label}] TIMED OUT after ${timeout_seconds}s" # Warn that the command was stopped for taking too long
	fi                                                                                                              # End of the timeout check
	log_message DEBUG "[${source_label}] finished with exit code ${exit_code} in $(($(date +%s) - started_epoch))s" # Log the exit code and how many seconds the command took
	return "$exit_code"                                                                                             # Pass the command's result back to the caller
} # End of run_logged_command

# ---------------- Network Retry Helpers ----------------

function wait_before_retry() { # Pauses between network retries
	log_message INFO "Waiting ${1}s before trying again..." # Tell the operator how long the pause will be
	sleep "$1" 9>&- &                                       # & runs sleep in the background so Bash can still react to signals
	wait "$!" || true                                       # $! is the sleep's process ID; a stop signal interrupts this wait immediately
} # End of wait_before_retry

function next_retry_delay() { # Calculates a longer pause for the next retry
	local delay=$(($1 * 2))                              # Double the previous pause
	if ((delay > NETWORK_RETRY_MAX_DELAY_SECONDS)); then # Check whether it now exceeds the configured maximum
		delay=$NETWORK_RETRY_MAX_DELAY_SECONDS # Limit it to the maximum
	fi                   # End of the limit check
	printf '%s' "$delay" # Print the number, so the caller can capture it with $(...)
} # End of next_retry_delay

function retry_network_command() { # Repeats one network command until it works or the attempt limit is reached
	local source_label="$1" timeout_seconds="$2" attempt=0 delay=$NETWORK_RETRY_DELAY_SECONDS # Set up the label, time limit, attempt counter and first pause
	shift 2                                                                                   # Remove the first two arguments, leaving the command
	while true; do                                                                            # Loop until a return statement leaves the function
		attempt=$((attempt + 1))                                            # Count this attempt
		if run_logged_command "$source_label" "$timeout_seconds" "$@"; then # Run the command; the if is true when it succeeds
			return 0 # Return 0, meaning success
		fi                                                                       # End of the success check
		log_message WARN "[${source_label}] attempt ${attempt} failed."          # Record the failed attempt
		if ((NETWORK_MAX_ATTEMPTS > 0 && attempt >= NETWORK_MAX_ATTEMPTS)); then # With a limit set, check whether it has been reached
			return 1 # Return 1, meaning failure
		fi                                 # End of the limit check
		wait_before_retry "$delay"         # Pause before trying again
		delay=$(next_retry_delay "$delay") # Make the following pause longer
	done # End of the retry loop
} # End of retry_network_command

function start_following_extra_logs() { # Shows other programs' log files in this console too
	local followed_log_file                                                                           # Holds one log file path
	[[ -n "$EXTRA_LOG_FILES" ]] || return 0                                                           # Do nothing if no extra logs were configured
	command -v tail >/dev/null || fail_and_exit "EXTRA_LOG_FILES is set but 'tail' is not installed." # The tail program is needed to follow a growing file
	for followed_log_file in $EXTRA_LOG_FILES; do                                                     # Unquoted on purpose, so the space-separated list splits into file names
		log_message INFO "Following other app's log: ${followed_log_file}"                                                   # Announce which file is being followed
		{ tail -n 0 -F --pid=$$ -- "$followed_log_file" 2>&1 | relay_output_to_log INFO "${followed_log_file##*/}"; } 9>&- & # tail -F follows new lines and stops when this script ($$) exits; 9>&- keeps the lock out of it
		FOLLOWER_PIDS+=("$!")                                                                                                # Save the background process ID for cleanup
	done # End of the file loop
} # End of start_following_extra_logs

# ---------------- Statistics ----------------

function log_statistics() { # Prints totals for compression and pushing
	local saved_bytes=$((TOTAL_BYTES_BEFORE - TOTAL_BYTES_AFTER)) saved_percent=0 uptime_seconds=0 # Calculate bytes saved and prepare two counters starting at zero
	if [[ $TOTAL_BYTES_BEFORE -gt 0 ]]; then                                                       # Avoid dividing by zero when nothing has been processed
		saved_percent=$((saved_bytes * 100 / TOTAL_BYTES_BEFORE)) # Saved bytes as a whole-number percentage of the original size
	fi                                  # End of the percentage calculation
	if [[ $STARTED_EPOCH -ne 0 ]]; then # Uptime only makes sense once the main loop has started
		uptime_seconds=$(($(date +%s) - STARTED_EPOCH)) # Current time minus start time
	fi                                                                                                                                                                                                                                                  # End of the uptime calculation
	log_message INFO "STATS: uptime=$(format_duration "$uptime_seconds") cycles=${CYCLE_NUMBER} compressed=${TOTAL_PDFS_COMPRESSED} (parallel=${TOTAL_PDFS_PARALLEL}) kept-original=${TOTAL_PDFS_KEPT_ORIGINAL} oversized-pdfs=${TOTAL_PDFS_OVERSIZED}" # Show running time, loop count and PDF counts
	log_message INFO "STATS: damaged PDFs removed=${TOTAL_PDFS_DELETED}"                                                                                                                                                                                # Show how many damaged PDFs were removed
	log_message INFO "STATS: PDF size before=$(format_bytes "$TOTAL_BYTES_BEFORE") after=$(format_bytes "$TOTAL_BYTES_AFTER") saved=$(format_bytes "$saved_bytes") (${saved_percent}%)"                                                                 # Show PDF sizes before and after, and the saving
	log_message INFO "STATS: pushes=${TOTAL_PUSHES} files-pushed=${TOTAL_FILES_PUSHED} data-pushed=$(format_bytes "$TOTAL_BYTES_PUSHED")"                                                                                                               # Show how many pushes, files and bytes were uploaded
} # End of log_statistics

function log_heartbeat_if_due() { # Prints a sign of life at regular intervals
	local current_epoch                                                                                                                                                                                                                                                                # Variable for the current time
	current_epoch=$(date +%s)                                                                                                                                                                                                                                                          # date +%s gives the time in seconds since 1970
	[[ $((current_epoch - LAST_HEARTBEAT_EPOCH)) -ge $HEARTBEAT_SECONDS ]] || return 0                                                                                                                                                                                                 # Leave early if the interval has not passed yet
	LAST_HEARTBEAT_EPOCH=$current_epoch                                                                                                                                                                                                                                                # Restart the interval from now
	log_message INFO "HEARTBEAT: files=${STAGED_FILE_COUNT}/${MAX_BATCH_SIZE}, bytes=${STAGED_BYTES}/${MAX_BATCH_BYTES}, time=${SECONDS_SINCE_LAST_PUSH}s/${MAX_SECONDS_BETWEEN_PUSHES}s, free disk repo=$(available_megabytes .) MB temp=$(available_megabytes "$WORK_DIRECTORY") MB" # Show progress toward the three push limits, plus free disk space
	log_statistics                                                                                                                                                                                                                                                                     # Follow it with the totals
} # End of log_heartbeat_if_due

# ---------------- Error Handling and Cleanup ----------------

function fail_and_exit() { # Single place for stopping the script after a serious problem
	log_message FATAL "$1 Exiting immediately." # Log the reason given as the argument
	exit 1                                      # Exit with failure; the EXIT trap still runs, and systemd can restart the script
} # End of fail_and_exit

function terminate_parallel_workers() { # Stops every Ghostscript chunk worker that is still running, with all its child processes
	local pid                                                                                    # One worker's process ID
	[[ ${#PARALLEL_WORKER_PIDS[@]} -gt 0 ]] || return 0                                          # Nothing to stop when no worker is running
	log_message WARN "Stopping ${#PARALLEL_WORKER_PIDS[@]} outstanding Ghostscript worker(s)..." # Tell the operator what is happening
	for pid in "${PARALLEL_WORKER_PIDS[@]}"; do                                                  # Ask every worker to stop
		kill -TERM -- "-${pid}" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true # A negative number targets the worker's whole process group (the worker, timeout and gs)
	done                                        # End of the polite round
	sleep 1                                     # Give the processes a moment to react
	for pid in "${PARALLEL_WORKER_PIDS[@]}"; do # Then make sure nothing survives
		kill -KILL -- "-${pid}" 2>/dev/null || true # Force-stop whatever is left in the group
		{ wait "$pid"; } 2>/dev/null || true        # Collect the worker so it does not stay as a zombie; its status does not matter
	done                    # End of the forced round
	PARALLEL_WORKER_PIDS=() # No workers are running any more
} # End of terminate_parallel_workers

function cleanup_on_exit() { # Runs automatically however the script ends
	local exit_code=$? follower_pid                               # $? must be read first, before another command overwrites the exit code
	[[ $OPTIONS_APPLIED -eq 1 ]] || return 0                      # If settings were never loaded, nothing was started
	log_message INFO "Shutting down with exit code ${exit_code}." # Record the exit code
	if [[ $STARTED_EPOCH -ne 0 ]]; then                           # Totals exist only if the main loop ran
		log_statistics # Print the final totals
	fi                                            # End of the totals check
	terminate_parallel_workers                    # Stop any Ghostscript workers before their folder is deleted
	for follower_pid in "${FOLLOWER_PIDS[@]}"; do # Loop over the background log readers
		kill "$follower_pid" 2>/dev/null || true # Stop each one, ignoring those that have already ended
	done                                                            # End of the reader loop
	if [[ -n "${WORK_DIRECTORY}" && -d "${WORK_DIRECTORY}" ]]; then # Make sure the temporary folder was created and still exists
		rm -rf -- "${WORK_DIRECTORY}" # Delete the temporary folder and its contents
	fi # End of the folder check
} # End of cleanup_on_exit

trap 'log_message FATAL "Command failed at line $LINENO: $BASH_COMMAND"' ERR # ERR trap: when a command fails unexpectedly, log its line number and text
trap 'log_message WARN "Stop signal received."; exit 130' INT TERM           # Ctrl-C (INT) or systemctl stop (TERM) exits with status 130, which then runs cleanup
trap cleanup_on_exit EXIT                                                    # EXIT trap: call cleanup_on_exit on every exit

# ---------------- Startup Checks ----------------

function verify_dependencies() { # Confirms every needed program is installed before any work starts
	local command_name                                                                                                                                              # Holds one program name
	for command_name in gs qpdf git stat sort head cut wc grep sed awk tr df id uname date sleep timeout mktemp mkdir cp mv rm chmod xargs flock cat nproc tail; do # The list of external programs the script relies on
		command -v "$command_name" >/dev/null || fail_and_exit "Dependency '${command_name}' is not installed or not in PATH." # command -v finds a program; if it cannot, stop with its name
	done                                   # End of the program loop
	if ! command -v fuser >/dev/null; then # fuser is optional and detects files that another process has open
		log_message DEBUG "'fuser' not found (package psmisc): relying on .part files and the settle time." # Explain which protections still apply without it
	fi # End of the fuser check
} # End of verify_dependencies

function acquire_single_instance_lock() { # Prevents two copies from staging and committing at once
	exec 9>"${LOCK_FILE}"                                                                               # Open the lock file on file descriptor 9, which stays open while the script runs
	flock --nonblock 9 || fail_and_exit "Another instance is already running (lock file ${LOCK_FILE})." # flock takes an exclusive lock; --nonblock fails at once if another copy holds it
} # End of acquire_single_instance_lock

function enter_repository_root() { # Moves to the top folder of the repository so all paths are relative to it
	local repository_root                                                                                                         # Will hold the repository's top folder
	cd -- "${REPOSITORY_DIRECTORY}"                                                                                               # Go to the configured folder; -- protects names that begin with a dash
	repository_root=$(git rev-parse --show-toplevel) || fail_and_exit "'${REPOSITORY_DIRECTORY}' is not inside a Git repository." # Ask Git for the top folder, and stop if this is not a repository
	cd -- "${repository_root}"                                                                                                    # Change into it
	log_message INFO "Watching repository: ${repository_root}"                                                                    # Record which repository is being watched
	[[ -z "$(git ls-files --unmerged)" ]] || fail_and_exit "The repository has unresolved conflicts."                             # Never commit conflict markers
	if rebase_is_in_progress; then fail_and_exit "A rebase is unfinished; finish or abort it first."; fi                          # A person must decide what to do
} # End of enter_repository_root

function prepare_atomic_staging_directory() { # Creates the folder where a compressed PDF waits just before it replaces the original
	ATOMIC_STAGING_DIRECTORY=$(git rev-parse --git-path auto-sync-tmp)        # Inside .git, so Git never sees it and it is normally on the same filesystem as the repository
	mkdir -p -- "$ATOMIC_STAGING_DIRECTORY"                                   # Create it if needed
	rm -f -- "${ATOMIC_STAGING_DIRECTORY}"/replace.*                          # Remove leftovers of a run that was killed half-way (the lock guarantees no other copy uses them)
	log_message INFO "Atomic replacement folder: ${ATOMIC_STAGING_DIRECTORY}" # Record where it is
} # End of prepare_atomic_staging_directory

function verify_remote_access() { # Proves that pushing can work before spending time on compression
	local upstream_name remote_name remote_url                                                                                                                                  # Variables for the branch, remote and address
	upstream_name=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null) || fail_and_exit "The current branch has no upstream. Run: git push -u origin <branch>" # @{u} means the upstream branch that the current branch tracks
	remote_name="${upstream_name%%/*}"                                                                                                                                          # %%/* removes everything from the first slash, leaving the remote name
	remote_url=$(git remote get-url "$remote_name" | sed -e 's#//[^/@]*@#//***@#')                                                                                              # Get the remote's address and use sed to hide any password or token in it
	log_message INFO "Upstream branch: ${upstream_name}; remote URL: ${remote_url}"                                                                                             # Show where changes will be pushed
	retry_network_command "git-ls-remote" 120 git ls-remote --heads "$remote_name" || fail_and_exit "Cannot reach remote '${remote_name}'."                                     # ls-remote contacts the server without changing anything; failures are retried
} # End of verify_remote_access

function prepare_work_directory() { # Creates a scratch folder for Ghostscript
	WORK_DIRECTORY=$(mktemp -d "${TMPDIR:-/tmp}/auto-sync.XXXXXX") # mktemp makes a uniquely named folder, replacing XXXXXX with random characters
} # End of prepare_work_directory

function verify_free_disk_space() { # Stops the script before a full disk can damage files or commits
	local repository_free work_free                                                                                             # Variables for the two free-space figures
	repository_free=$(available_megabytes .)                                                                                    # Free space where the repository is
	work_free=$(available_megabytes "$WORK_DIRECTORY")                                                                          # Free space where temporary files are
	[[ $repository_free -ge $MIN_FREE_DISK_MB ]] || fail_and_exit "Only ${repository_free} MB free where the repository lives." # Stop if the repository disk is below the minimum
	[[ $work_free -ge $MIN_FREE_DISK_MB ]] || fail_and_exit "Only ${work_free} MB free in the temp directory."                  # Stop if the temporary disk is below the minimum
} # End of verify_free_disk_space

function log_environment_report() { # Records details that help when investigating a problem
	log_message INFO "PID $$, user $(id -un), host ${HOSTNAME:-unknown}"                                                           # Process ID ($$), user and computer name
	log_message INFO "System: $(uname -sr), bash ${BASH_VERSION}"                                                                  # Operating system kernel and Bash version
	log_message INFO "Tools: $(git --version), ghostscript $(gs --version), qpdf $(qpdf --version | sed -n 1p)"                    # Installed Git, Ghostscript and QPDF versions
	log_message INFO "Resources: $(nproc) CPU core(s), $(available_memory_megabytes) MB memory available (0 = unknown)"            # Figures used to size the parallel worker pool
	log_message INFO "Git: branch $(git rev-parse --abbrev-ref HEAD), HEAD $(git rev-parse --short HEAD 2>/dev/null || echo none)" # Current branch and short commit ID
	log_message INFO "Changes pending at startup: $(git status --porcelain --untracked-files=all | wc -l) file(s)"                 # Count the lines of git status, one for each changed file
} # End of log_environment_report

# ---------------- Git Helpers ----------------

function count_staged_files() { # Counts the files waiting to be committed
	git diff --cached --name-only --no-renames | wc -l # --cached compares the staging area with the last commit; wc -l counts the names
} # End of count_staged_files

function count_staged_bytes() { # Adds up the sizes of the staged files
	git diff --cached --name-only -z --no-renames --diff-filter=AMT | { xargs -0 -r stat -c %s -- 2>/dev/null || true; } | awk '{ total += $1 } END { print total + 0 }' # -z and -0 handle any file name; stat gets each size and awk totals them; vanished files are ignored
} # End of count_staged_bytes

function add_local_ignore_rule() { # Ignores one path locally without changing .gitignore
	local ignore_rule="$1" exclude_file                                                  # The rule is the first argument
	exclude_file=$(git rev-parse --git-path info/exclude)                                # Locate the private ignore file
	mkdir -p -- "${exclude_file%/*}"                                                     # ${exclude_file%/*} is its folder; mkdir -p creates it if needed
	if [[ -f "$exclude_file" ]] && grep -q -x -F -- "$ignore_rule" "$exclude_file"; then # Check whether the exact rule is already present
		return 0 # Leave without adding a duplicate
	fi                                                                                                      # End of the duplicate check
	if [[ -s $exclude_file && -n $(tail -c 1 -- "$exclude_file") ]]; then printf '\n' >>"$exclude_file"; fi # End an unterminated last line first
	printf '%s\n' "$ignore_rule" >>"$exclude_file"                                                          # >> appends the rule at the end of the file
	log_message INFO "Added local ignore rule '${ignore_rule}'"                                             # Record the new rule
} # End of add_local_ignore_rule

function pdf_is_finished_downloading() { # Returns success only when a PDF looks complete and unused
	local pdf_path="$1" modified_epoch now age # The path, its modification time, the current time and the age
	modified_epoch=$(stat -c %Y -- "$pdf_path" 2>/dev/null) || {
		log_message INFO "DENIED '${pdf_path}': file no longer exists" >&2; return 1
	}                                    # %Y is the last modification time
	printf -v now '%(%s)T' -1            # Store the current Unix time in "now"
	age=$((now - modified_epoch))        # Number of seconds since the file was modified
	if [[ -e "${pdf_path}.part" ]]; then # A matching .part file means it is still downloading
		log_message INFO "DENIED '${pdf_path}' (modified ${age}s ago): a .part file exists" >&2 # Report the reason on the error stream
		return 1                                                                                # Not ready
	fi                                    # End of the .part check
	if ((age < PDF_SETTLE_SECONDS)); then # Changed within the settle period
		log_message INFO "DENIED '${pdf_path}' (modified ${age}s ago): must be unchanged for ${PDF_SETTLE_SECONDS}s" >&2 # Report the reason
		return 1                                                                                                         # Not ready
	fi                                                                          # End of the age check
	if command -v fuser >/dev/null && fuser -s -- "$pdf_path" 2>/dev/null; then # Does any process have the file open?
		log_message INFO "DENIED '${pdf_path}' (modified ${age}s ago): another process has it open" >&2 # Report the reason
		return 1                                                                                        # Not ready
	fi # End of the open-file check
} # End of pdf_is_finished_downloading

function filter_finished_pdfs() { # Passes on up to $1 PDFs that pass all the readiness checks
	local limit="$1" approved=0 pdf_path modified_epoch now # Limit, counter, the path and the two times
	while IFS= read -r -d '' pdf_path; do                   # Read NUL-separated names, so spaces and newlines are safe
		if ((approved < limit)) && pdf_is_finished_downloading "$pdf_path"; then # Run the readiness checks while there is room
			modified_epoch=$(stat -c %Y -- "$pdf_path" 2>/dev/null) || continue                                        # Read the modification time
			printf -v now '%(%s)T' -1                                                                                  # Current Unix time
			log_message INFO "APPROVED '${pdf_path}' (modified $((now - modified_epoch))s ago): ready to compress" >&2 # Report the approval
			printf '%s\0' "$pdf_path"                                                                                  # Output the path followed by a NUL byte
			approved=$((approved + 1))                                                                                 # One less place in the batch
		fi # End of the check
	done # End of the reading loop
} # End of filter_finished_pdfs

# Reads "mtime<TAB>size<TAB>path" records and keeps settled ones.
function filter_settled_pdfs() { # Quickly removes recently modified files using only Bash
	local record tab=$'\t' modified_epoch size_and_path now # One record and its parts
	printf -v now '%(%s)T' -1                               # Read the current time once for all records
	while IFS= read -r -d '' record; do                     # Read one NUL-separated record at a time
		modified_epoch="${record%%"$tab"*}"                     # Text before the first tab: the modification time
		size_and_path="${record#*"$tab"}"                       # Text after the first tab: the size and path
		if ((now - modified_epoch >= PDF_SETTLE_SECONDS)); then # Unchanged long enough?
			printf '%s\0' "$size_and_path" # Pass the size and path to the next stage
		elif [[ $LOG_EVERY_SKIPPED_PDF == "1" ]]; then # Otherwise report it if that setting is on
			log_message INFO "DENIED '${size_and_path#*"$tab"}' (modified $((now - modified_epoch))s ago): must be unchanged for ${PDF_SETTLE_SECONDS}s" >&2 # Report the reason
		fi # End of the age test
	done # End of the record loop
} # End of filter_settled_pdfs

# Keeps broken files from filling the batch. A file comes back when it changes or its deletion is due.
function skip_known_invalid_pdfs() { # Drops "size<TAB>path" records of PDFs that are being skipped
	local record path now due           # One record, its path, the time now and the deletion time
	printf -v now '%(%s)T' -1           # Current Unix time
	while IFS= read -r -d '' record; do # Read one NUL-separated record at a time
		path="${record#*$'\t'}"                                                                                                             # The path follows the first tab
		if [[ -n "${INVALID_PDFS["$path"]:-}" && "${INVALID_PDFS["$path"]}" == "$(stat -c '%Y %s' -- "$path" 2>/dev/null || true)" ]]; then # Known and unchanged
			due=${INVALID_DUE["$path"]:-0}        # 0 means it is never deleted
			((due > 0 && now >= due)) || continue # Skip it until deletion is due
		fi                      # End of the known-file check
		printf '%s\0' "$record" # Pass the record on
	done # End of the record loop
} # End of skip_known_invalid_pdfs

function list_pdfs_to_compress() { # Produces the list of PDFs to compress, smallest first
	{ # Braces combine the output of two commands into one stream
		git ls-files -z --others --exclude-standard # List files Git does not track yet, respecting .gitignore
		git diff --name-only -z --diff-filter=MT    # List tracked files that were modified (M) or changed type (T)
	} | # Send the combined list into the pipeline
		{ grep -z -i '\.pdf$' || true; } |                                     # Keep names ending in .pdf, ignoring case; || true allows no matches
		{ xargs -0 -r stat --printf='%Y\t%s\t%n\0' -- 2>/dev/null || true; } | # Print time, size and name for each file, separated by tabs
		filter_settled_pdfs |                                                  # Remove files that changed too recently
		skip_known_invalid_pdfs |                                              # Remove known damaged files
		sort -z -n |                                                           # Sort by the leading number, which is now the size
		cut -z -f2- |                                                          # Cut off the size column, leaving the path
		filter_finished_pdfs "$1"                                              # Run the slower checks, then limit to the room left ($1)
} # End of list_pdfs_to_compress

# Keeps settled files that fit GitHub and the batch. Logs go to stderr.
function filter_stageable_files() { # Decides which non-PDF files may be staged, and reports each decision
	local room_bytes="$1" room_files="$2" path size modified now age # Room left in the batch, then per-file values
	while IFS= read -r -d '' path; do                                # Read NUL-separated paths
		if [[ ! -e $path && ! -L $path ]]; then # The file is missing from disk
			if ! git --literal-pathspecs ls-files --error-unmatch -- "$path" >/dev/null 2>&1; then # Is it unknown to Git?
				log_message INFO "DENIED '${path}': disappeared before it could be staged" >&2 # Report the reason
			elif ((room_files > 0)); then # A tracked deletion that fits in the batch
				log_message INFO "APPROVED '${path}': deleted file" >&2 # Report the approval
				room_files=$((room_files - 1))                          # One less place in the batch
				printf '%s\0' "$path"                                   # Output the path
			else # The batch has no places left
				log_message INFO "DENIED '${path}': batch is full, waits for the next one" >&2 # Report the reason
			fi       # End of the deletion checks
			continue # Go to the next path
		fi                                                                            # End of the missing-file case
		read -r modified size < <(stat -c '%Y %s' -- "$path" 2>/dev/null) || continue # Read modification time and size
		printf -v now '%(%s)T' -1                                                     # Current Unix time
		age=$((now - modified))                                                       # Seconds since the file was modified
		if ((age < PDF_SETTLE_SECONDS)); then                                         # Changed within the settle period
			log_message INFO "DENIED '${path}' (modified ${age}s ago): must be unchanged for ${PDF_SETTLE_SECONDS}s" >&2 # Report the reason
		elif ((size > GITHUB_MAX_FILE_BYTES)); then # Over GitHub's per-file limit
			if ! git --literal-pathspecs ls-files --error-unmatch -- "$path" >/dev/null 2>&1; then exclude_oversized_file "$path" >&2; fi # Ignore it if untracked
			log_message INFO "DENIED '${path}' (modified ${age}s ago): over the GitHub file limit" >&2                                    # Report the reason
		elif ((room_files <= 0 || room_bytes <= 0)); then # "About" the byte limit: the last file may overshoot
			log_message INFO "DENIED '${path}' (modified ${age}s ago): batch is full, waits for the next one" >&2 # Report the reason
		else # Every check passed
			log_message INFO "APPROVED '${path}' (modified ${age}s ago)" >&2 # Report the approval
			room_files=$((room_files - 1))                                   # One less place in the batch
			room_bytes=$((room_bytes - size))                                # Less space in the batch
			printf '%s\0' "$path"                                            # Output the path
		fi # End of the checks
	done # End of the path loop
} # End of filter_stageable_files

function list_other_changed_files() { # Lists non-PDF changes and deletions that can be staged
	local maximum_files="$1" room_bytes="$2" # The limits are a file count and a byte count
	{                                        # Braces combine three Git listings
		git ls-files -z --others --exclude-standard | grep -z -v -i '\.pdf$' || true # New non-PDF files; grep -v excludes the PDFs
		git diff --name-only -z --diff-filter=MT | grep -z -v -i '\.pdf$' || true    # Modified non-PDF files
		git diff --name-only -z --diff-filter=D                                      # Deleted files of any type, including PDFs
	} | sort -z -u | filter_stageable_files "$room_bytes" "$maximum_files" # Remove duplicates, apply the file checks, then limit the count
} # End of list_other_changed_files

# ---------------- Phase 1: PDF Compression ----------------

function exclude_oversized_file() { # Excludes a file that GitHub would refuse, so it cannot block every push
	local escaped_path                                                               # Holds the path with special characters escaped
	escaped_path=$(printf '%s' "$1" | sed -e 's/[][\\*?]/\\&/g')                     # sed puts a backslash before [ ] \ * ? so the path is matched literally
	add_local_ignore_rule "/${escaped_path}"                                         # The leading / anchors the rule to the repository root
	log_message WARN "'$1' exceeds the GitHub size limit and is now ignored by Git." # Tell the operator the file will not be uploaded
} # End of exclude_oversized_file

# -----------------------------------------------------------------------------
# PARALLEL COMPRESSION OVERVIEW
# Ghostscript's pdfwrite engine uses one CPU core per run, so a PDF with
# hundreds of pages compresses slowly. For PDFs with more than
# PARALLEL_COMPRESSION_CHUNK_PAGES (25) pages the script therefore:
#   1. counts the pages with QPDF (count_pdf_pages),
#   2. splits the pages into blocks of PARALLEL_COMPRESSION_CHUNK_PAGES pages (the last block may be shorter),
#   3. compresses the chunks with several Ghostscript processes at once
#      (run_chunk_pool, at most CHUNK_WORKER_COUNT at a time),
#   4. merges the compressed chunks in their original order with QPDF,
#   5. validates the merged file (integrity and page count),
#   6. replaces the original only if the result is valid and smaller.
# The original file is never read or modified by the workers: all splitting, compressing
# and merging happens on a private copy in the temporary folder (${TMPDIR:-/tmp}).
# The original is touched only in step 6, once the complete merged file is valid. Every worker uses its own
# input, output and status file inside a private folder that is deleted
# afterwards. Smaller PDFs skip all of this and use the single Ghostscript run.
# -----------------------------------------------------------------------------

function build_ghostscript_options() { # Builds the Ghostscript options once; single-process and chunk compression use the same ones
	GHOSTSCRIPT_OPTIONS=(-sDEVICE=pdfwrite -dCompatibilityLevel=1.4 "-dPDFSETTINGS=${GHOSTSCRIPT_QUALITY}" -dNOPAUSE -dBATCH) # Write a PDF with the chosen preset and exit when finished
	if [[ $LOG_LEVEL_NUMBER -gt 1 ]]; then                                                                                    # At INFO level or quieter, extra output is not wanted
		GHOSTSCRIPT_OPTIONS+=(-dQUIET) # -dQUIET suppresses Ghostscript's messages
	fi # End of the verbosity check
} # End of build_ghostscript_options

# QPDF exit code 0 = success, 2 = error, 3 = success with warnings; 0 and 3 are accepted below.
function count_pdf_pages() { # Prints the page count of a PDF; fails unless QPDF reports a positive whole number
	local pdf_file="$1" page_text exit_code=0                                                               # The file to inspect, the text QPDF printed and its exit code
	if [[ $pdf_file == [-@]* ]]; then pdf_file="./$pdf_file"; fi                                            # QPDF would read such a name as an option or argument file
	page_text=$(timeout "$QPDF_TIMEOUT_SECONDS" qpdf --show-npages "$pdf_file" 2>/dev/null) || exit_code=$? # --show-npages prints only the number of pages
	if [[ $exit_code -ne 0 && $exit_code -ne 3 ]]; then                                                     # Exit code 3 only means "warnings"; anything else is a real failure
		return 1 # Report failure to the caller
	fi                                       # End of the exit code check
	[[ $page_text =~ ^[0-9]+$ ]] || return 1 # The answer must consist of digits only
	page_text=$((10#$page_text))             # Read it as base ten
	((page_text > 0)) || return 1            # A PDF with no pages is not valid for this purpose
	printf '%s' "$page_text"                 # Print the number so the caller can capture it
} # End of count_pdf_pages

# Used for every chunk, for the merged file and for single-process output.
# A file is accepted only if QPDF can read all of it AND it has exactly the expected pages.
function validate_compressed_pdf() { # Checks a compressed PDF: integrity first, then the page count
	local pdf_file="$1" expected_pages="$2" check_label="${3:-qpdf-check}" actual_pages           # The file, the page count it must have and the log label
	if ! run_logged_command "$check_label" "$QPDF_TIMEOUT_SECONDS" qpdf --check "$pdf_file"; then # qpdf --check parses the whole file and reports damage or warnings
		log_message WARN "VALIDATION FAILED '${pdf_file}': qpdf --check did not pass" # Explain which check failed
		return 1                                                                      # Not valid
	fi                                                     # End of the integrity check
	if ! actual_pages=$(count_pdf_pages "$pdf_file"); then # Read the page count of the result
		log_message WARN "VALIDATION FAILED '${pdf_file}': page count could not be read" # Explain which check failed
		return 1                                                                         # Not valid
	fi                                          # End of the page count read
	if ((actual_pages != expected_pages)); then # Every page must still be there
		log_message WARN "VALIDATION FAILED '${pdf_file}': ${actual_pages} pages, expected ${expected_pages}" # Show both numbers
		return 1                                                                                              # Not valid
	fi                                                                           # End of the page count comparison
	log_message DEBUG "VALIDATED '${pdf_file}': readable, ${actual_pages} pages" # Record the success
} # End of validate_compressed_pdf

# Returns 0 = valid, 1 = damaged (may be deleted), 2 = could not be checked (always kept).
function validate_source_pdf() { # Checks a PDF before it is split or compressed
	local pdf_file="$1" label_path="$2" report exit_code=0 pages                                     # File to check, name for the log and results
	report=$(timeout "$QPDF_TIMEOUT_SECONDS" qpdf --check "$pdf_file" 2>&1) || exit_code=$?          # Parse the whole file
	if grep -q -i -E ': invalid password|encryption filter|unsupported .*encrypt' <<<"$report"; then # Protected, not damaged
		log_message WARN "UNCHECKED '${label_path}': password or unsupported encryption; file kept" # Explain
		return 2                                                                                    # Keep it
	fi                                                                                                                                                                                                                                                                    # End of the encryption check
	if [[ $exit_code -eq 0 || $exit_code -eq 2 || $exit_code -eq 3 ]] && grep -q -i -E "file is damaged|reconstruct cross-reference|error decoding stream|unexpected EOF|recovered stream length|can't find PDF header|unable to find (trailer|/Root)" <<<"$report"; then # Real damage
		log_message WARN "INVALID PDF '${label_path}': ${report}" # Show what QPDF found
		return 1                                                  # Damaged
	fi                                                  # End of the damage check
	if [[ $exit_code -ne 0 && $exit_code -ne 3 ]]; then # Timeout, crash or another failure that proves nothing
		log_message WARN "UNCHECKED '${label_path}': qpdf --check exit ${exit_code}; file kept: ${report}" # Explain
		return 2                                                                                           # Keep it
	fi                                              # End of the exit code check
	if ! pages=$(count_pdf_pages "$pdf_file"); then # Must have a positive page count
		log_message WARN "INVALID PDF '${label_path}': no readable pages" # Explain
		return 1                                                          # Damaged
	fi                                                             # End of the page check
	log_message INFO "VALID PDF '${label_path}': ${pages} page(s)" # Record the success
} # End of validate_source_pdf

# An untracked file is removed. A tracked file is restored from Git, so that a bad
# overwrite never deletes the good copy on GitHub.
function handle_invalid_pdf() { # Deletes a damaged PDF, or remembers it for later
	local pdf_path="$1" signature="$2" verdict="$3" now due=0                      # Path, "mtime size", validation result and timing
	printf -v now '%(%s)T' -1                                                      # Current Unix time
	if [[ $verdict -eq 1 && $DELETE_INVALID_PDFS == "1" && ! -L $pdf_path ]]; then # Only proven damage, never a link
		due=$((${signature%% *} + INVALID_PDF_DELETE_AFTER_SECONDS)) # Modification time plus the waiting period
	fi                                                                                        # End of the eligibility check
	INVALID_PDFS["$pdf_path"]="$signature"                                                    # Do not retry until it changes
	INVALID_DUE["$pdf_path"]=$due                                                             # When to delete it
	((due > 0 && now >= due)) || return 0                                                     # Not due yet, or never
	[[ "$(stat -c '%Y %s' -- "$pdf_path" 2>/dev/null || true)" == "$signature" ]] || return 0 # It changed, so check again later
	pdf_is_finished_downloading "$pdf_path" || return 0                                       # Never delete a file in use
	if git --literal-pathspecs ls-files --error-unmatch -- "$pdf_path" >/dev/null 2>&1; then  # Tracked by Git
		run_logged_command "git-restore" "$GIT_LOCAL_TIMEOUT_SECONDS" git --literal-pathspecs checkout -- "$pdf_path" || fail_and_exit "Failed to restore '${pdf_path}'." # Put the good copy back
		log_message WARN "RESTORED '${pdf_path}': the damaged version was discarded"                                                                                      # Report it
	else # A new file
		rm -f -- "$pdf_path"                                 # Delete it permanently
		log_message WARN "DELETED damaged PDF '${pdf_path}'" # Report it
	fi                                                       # End of the tracked check
	unset 'INVALID_PDFS[$pdf_path]' 'INVALID_DUE[$pdf_path]' # Forget it
	TOTAL_PDFS_DELETED=$((TOTAL_PDFS_DELETED + 1))           # Count it
} # End of handle_invalid_pdf

# The pool size is the smallest of: CPU cores, MAX_PARALLEL_GS_PROCESSES,
# free memory / 1024 MB, and the number of chunks. It is at least 1.
# The chunk count itself is independent of this number.
function choose_worker_count() { # Decides how many Ghostscript processes may run at once; the result goes into CHUNK_WORKER_COUNT
	local chunk_total="$1" cpu_cores memory_mb memory_workers=0 workers mb_per_process=1024 # Chunk count, the limiting figures, and the memory (MB) budgeted per Ghostscript process
	cpu_cores=$(nproc 2>/dev/null || echo 1)                                                # Number of CPU cores available to this process
	[[ $cpu_cores =~ ^[0-9]+$ ]] || cpu_cores=1                                             # Fall back to one core if the answer is not a number
	((cpu_cores >= 1)) || cpu_cores=1                                                       # There is always at least one core
	memory_mb=$(available_memory_megabytes)                                                 # Memory that can be used without swapping; 0 means unknown
	workers=$cpu_cores                                                                      # Start from the CPU limit
	if ((workers > MAX_PARALLEL_GS_PROCESSES)); then                                        # Apply the configured maximum
		workers=$MAX_PARALLEL_GS_PROCESSES # Never exceed it
	fi                         # End of the maximum check
	if ((memory_mb > 0)); then # Apply the memory limit only when memory is known
		memory_workers=$((memory_mb / mb_per_process)) # How many processes fit into free memory
		((memory_workers >= 1)) || memory_workers=1    # Always allow one process, so compression can still work
		if ((workers > memory_workers)); then          # Memory is the tighter limit
			workers=$memory_workers # Use it
		fi # End of the memory comparison
	fi                                 # End of the memory limit
	if ((workers > chunk_total)); then # More workers than chunks would be idle
		workers=$chunk_total # One worker per chunk at most
	fi                                                                                                                                                                                                                            # End of the chunk limit
	((workers >= 1)) || workers=1                                                                                                                                                                                                 # Safety net: never fewer than one
	CHUNK_WORKER_COUNT=$workers                                                                                                                                                                                                   # Publish the result
	log_message INFO "WORKERS: ${workers} at once for ${chunk_total} chunk(s) (cpu cores=${cpu_cores}, memory available=${memory_mb} MB [0=unknown], max=${MAX_PARALLEL_GS_PROCESSES}, ${mb_per_process} MB assumed per process)" # Explain the decision
} # End of choose_worker_count

# One worker handles one chunk from start to finish:
#   cut the page range out of the input copy -> compress it -> validate it.
# It returns 0 on success and 1 on any failure; the pool reads that result.
function compress_chunk_worker() { # Runs inside a background subshell: cuts one page range out of the PDF, compresses it and validates it
	local tag="$1" first_page="$2" last_page="$3" chunk_total="$4" source_pdf="$5" chunk_dir="$6" label_path="$7"                    # Chunk number, its page range, the chunk count, the input copy, the work folder and the original path for logs
	local raw_chunk="${chunk_dir}/chunk_${tag}.pdf" packed_chunk="${chunk_dir}/compressed_${tag}.pdf"                                # Unique input and output files for this chunk
	local expected_pages=$((last_page - first_page + 1)) exit_code=0 raw_size packed_size                                            # Pages this chunk must keep, and working variables
	log_message INFO "CHUNK ${tag}/${chunk_total} of '${label_path}': pages ${first_page}-${last_page} (${expected_pages}) starting" # Announce the chunk

	run_logged_command "qpdf-split ${tag}" "$QPDF_TIMEOUT_SECONDS" qpdf "$source_pdf" --pages "$source_pdf" "${first_page}-${last_page}" -- "$raw_chunk" || exit_code=$? # Extract the page range; the input is the first file so document-level data is kept
	if [[ $exit_code -ne 0 && $exit_code -ne 3 ]]; then                                                                                                                  # Exit code 3 means warnings only
		log_message WARN "CHUNK ${tag}/${chunk_total} of '${label_path}': page extraction failed (exit ${exit_code})" # Say what failed
		return 1                                                                                                      # Report failure to the pool
	fi                               # End of the extraction check
	if [[ ! -s "$raw_chunk" ]]; then # The extracted file must exist and not be empty
		log_message WARN "CHUNK ${tag}/${chunk_total} of '${label_path}': page extraction produced no file" # Say what failed
		return 1                                                                                            # Report failure to the pool
	fi                                     # End of the existence check
	raw_size=$(stat -c %s -- "$raw_chunk") # Size before compression, for the log

	exit_code=0                                                                                                                                                                                        # Reset for the next command
	run_logged_command "ghostscript chunk ${tag}/${chunk_total} ${label_path}" "$GHOSTSCRIPT_TIMEOUT_SECONDS" gs "${GHOSTSCRIPT_OPTIONS[@]}" -sOutputFile="$packed_chunk" "$raw_chunk" || exit_code=$? # Compress this chunk with the same options as a normal PDF
	if ((exit_code != 0)); then                                                                                                                                                                        # Failure or timeout
		log_message WARN "CHUNK ${tag}/${chunk_total} of '${label_path}': Ghostscript failed or timed out (exit ${exit_code})" # Say what failed
		return 1                                                                                                               # Report failure to the pool
	fi                                  # End of the Ghostscript check
	if [[ ! -s "$packed_chunk" ]]; then # The output must exist and not be empty
		log_message WARN "CHUNK ${tag}/${chunk_total} of '${label_path}': Ghostscript produced an empty file" # Say what failed
		return 1                                                                                              # Report failure to the pool
	fi                    # End of the existence check
	rm -f -- "$raw_chunk" # The uncompressed chunk is no longer needed, which saves disk space

	validate_compressed_pdf "$packed_chunk" "$expected_pages" "qpdf-check ${tag}" || return 1                                              # The chunk must be readable and keep all its pages
	packed_size=$(stat -c %s -- "$packed_chunk")                                                                                           # Size after compression, for the log
	log_message INFO "CHUNK ${tag}/${chunk_total} of '${label_path}': done, $(format_bytes "$raw_size") -> $(format_bytes "$packed_size")" # Report the result
} # End of compress_chunk_worker

# The pool keeps up to CHUNK_WORKER_COUNT workers running. Each worker is a
# background subshell that writes its exit code to status_<chunk> when it ends.
# 'set -m' (job control) gives each worker its own process group, so on a failure
# or a stop signal the worker, its 'timeout' and its 'gs' can be killed together.
# The first failed chunk stops all other workers, because the merge could not
# succeed anyway.
function run_chunk_pool() { # Runs all chunks with at most CHUNK_WORKER_COUNT Ghostscript processes at the same time
	local source_pdf="$1" chunk_dir="$2" chunk_total="$3" total_pages="$4" label_path="$5"                  # Input copy, work folder, chunk count, page count and the original path for logs
	local width=3 next_chunk=1 first_page=1 last_page this_pages tag pid status_text pool_failed=0 kept_pid # Counters and working variables
	local -A tag_of_pid=()                                                                                  # Maps each running worker's process ID to its chunk number
	local remaining_pids=()                                                                                 # Scratch list used when a worker is removed
	if ((${#chunk_total} > width)); then width=${#chunk_total}; fi                                          # Enough digits for the chunk numbers so file names sort correctly
	PARALLEL_WORKER_PIDS=()                                                                                 # No workers yet
	set -m                                                                                                  # Job control: every background job gets its own process group, so a whole worker (timeout, gs) can be stopped at once
	while true; do                                                                                          # Loop until all chunks are done or one has failed
		while ((pool_failed == 0 && next_chunk <= chunk_total && ${#tag_of_pid[@]} < CHUNK_WORKER_COUNT)); do # Start workers while there is a free slot and work left
			this_pages=$PARALLEL_COMPRESSION_CHUNK_PAGES                                                            # A full block has this many pages
			if ((first_page + this_pages - 1 > total_pages)); then this_pages=$((total_pages - first_page + 1)); fi # The last block takes whatever pages are left
			last_page=$((first_page + this_pages - 1))                                                              # Last page of this chunk
			printf -v tag '%0*d' "$width" "$next_chunk"                                                             # Zero-padded chunk number such as 003
			rm -f -- "${chunk_dir}/status_${tag}"                                                                   # No stale status file
			( # The worker runs in a subshell in the background
				worker_code=0                                                                                                                     # Exit status of this worker
				compress_chunk_worker "$tag" "$first_page" "$last_page" "$chunk_total" "$source_pdf" "$chunk_dir" "$label_path" || worker_code=$? # Do the work and remember how it ended
				printf '%s\n' "$worker_code" >"${chunk_dir}/status_${tag}"                                                                        # Write the result where the pool can read it
			) 9>&- &                       # 9>&- keeps the lock file descriptor out of the worker
			pid=$!                         # Process ID of the worker, which is also its process group ID
			tag_of_pid[$pid]=$tag          # Remember which chunk it handles
			PARALLEL_WORKER_PIDS+=("$pid") # Track it for cleanup
			first_page=$((last_page + 1))  # The next chunk starts after this one
			next_chunk=$((next_chunk + 1)) # Move on to the next chunk
		done                               # End of the starting loop
		((${#tag_of_pid[@]} > 0)) || break # Nothing running and nothing to start: finished
		wait -n || true                    # Sleep until any worker ends; the status is read from the status file instead
		for pid in "${!tag_of_pid[@]}"; do # Look at every worker we started
			if kill -0 "$pid" 2>/dev/null; then continue; fi                                 # Still running: leave it
			tag="${tag_of_pid[$pid]}"                                                        # Its chunk number
			status_text=$(cat -- "${chunk_dir}/status_${tag}" 2>/dev/null || echo "missing") # Its result; "missing" means it was killed before it could report
			unset 'tag_of_pid[$pid]'                                                         # It is no longer running
			remaining_pids=()                                                                # Rebuild the cleanup list without it
			for kept_pid in "${PARALLEL_WORKER_PIDS[@]}"; do                                 # Walk through the tracked workers
				[[ $kept_pid == "$pid" ]] || remaining_pids+=("$kept_pid") # Keep every other one
			done                                          # End of the rebuild
			PARALLEL_WORKER_PIDS=("${remaining_pids[@]}") # Store the new list
			if [[ $status_text != "0" ]]; then            # The chunk failed
				log_message WARN "CHUNK ${tag}/${chunk_total} of '${label_path}' FAILED (status ${status_text}); stopping all workers" # Report it
				pool_failed=1                                                                                                          # No new chunks will start
			fi # End of the status check
		done                          # End of the scan
		if ((pool_failed == 1)); then # After a failure
			terminate_parallel_workers # Stop the remaining workers right away
			break                      # Leave the pool
		fi # End of the failure handling
	done                  # End of the pool loop
	set +m                # Switch job control off again
	return "$pool_failed" # 0 when every chunk succeeded, 1 otherwise
} # End of run_chunk_pool

# Returns 0 and leaves the validated result in $output_pdf, or returns 1 and leaves
# nothing behind. It only reads $input_pdf, which is a private copy of the original.
function compress_pdf_in_parallel() { # Splits a PDF into page ranges, compresses them concurrently, merges and validates the result
	local pdf_path="$1" input_pdf="$2" output_pdf="$3" total_pages="$4"                                                                     # Original path (for logs), the private copy to read, where the result goes and its page count
	local chunk_total chunk_dir merged_pdf started_epoch width=3 index tag merge_arguments=() first_compressed                              # Working variables
	started_epoch=$(date +%s)                                                                                                               # Remember the start time
	chunk_total=$(((total_pages + PARALLEL_COMPRESSION_CHUNK_PAGES - 1) / PARALLEL_COMPRESSION_CHUNK_PAGES))                                # Round up: 26 pages -> 2 blocks (25 + 1), so no block is empty
	if ((${#chunk_total} > width)); then width=${#chunk_total}; fi                                                                          # Same file name width as in the pool
	choose_worker_count "$chunk_total"                                                                                                      # Decide how many processes may run at once
	log_message INFO "PARALLEL COMPRESSION '${pdf_path}': ${total_pages} pages -> ${chunk_total} chunk(s), ${CHUNK_WORKER_COUNT} at a time" # Announce the plan
	chunk_dir=$(mktemp -d "${WORK_DIRECTORY}/parallel.XXXXXX")                                                                              # A private folder for this PDF's chunks, inside the work directory

	if ! run_chunk_pool "$input_pdf" "$chunk_dir" "$chunk_total" "$total_pages" "$pdf_path"; then # Compress all chunks
		log_message WARN "PARALLEL COMPRESSION '${pdf_path}': a chunk failed" # Report it
		rm -rf -- "$chunk_dir"                                                # Remove this PDF's temporary chunks only
		return 1                                                              # The caller decides what happens next
	fi # End of the pool check

	merged_pdf="${chunk_dir}/merged.pdf"                  # Where the merged document will be written
	printf -v tag '%0*d' "$width" 1                       # Number of the first chunk
	first_compressed="${chunk_dir}/compressed_${tag}.pdf" # The first chunk is the primary input, so its document-level data is kept
	for ((index = 2; index <= chunk_total; index++)); do  # Add the other chunks in page order
		printf -v tag '%0*d' "$width" "$index"                        # Zero-padded chunk number
		merge_arguments+=("${chunk_dir}/compressed_${tag}.pdf" "1-z") # Every page of this chunk
	done                                                                                                                                                          # End of the argument loop
	local merge_exit_code=0                                                                                                                                       # Exit code of the merge
	run_logged_command "qpdf-merge" "$QPDF_TIMEOUT_SECONDS" qpdf "$first_compressed" --pages . 1-z "${merge_arguments[@]}" -- "$merged_pdf" || merge_exit_code=$? # "." means the primary input; the rest are appended in order
	if [[ ($merge_exit_code -ne 0 && $merge_exit_code -ne 3) || ! -s "$merged_pdf" ]]; then                                                                       # Exit code 3 means warnings only
		log_message WARN "PARALLEL COMPRESSION '${pdf_path}': merging failed (exit ${merge_exit_code})" # Report it
		rm -rf -- "$chunk_dir"                                                                          # Remove this PDF's temporary chunks only
		return 1                                                                                        # The caller decides what happens next
	fi # End of the merge check

	if ! validate_compressed_pdf "$merged_pdf" "$total_pages" "qpdf-check merged"; then # Integrity and page count of the merged document
		rm -rf -- "$chunk_dir" # Remove this PDF's temporary chunks only
		return 1               # The caller decides what happens next
	fi                                                                                                   # End of the validation
	mv -- "$merged_pdf" "$output_pdf"                                                                    # Same filesystem (both in the work directory), so this is a rename
	rm -rf -- "$chunk_dir"                                                                               # The chunks are no longer needed
	log_message INFO "PARALLEL COMPRESSION '${pdf_path}': finished in $(($(date +%s) - started_epoch))s" # Report the duration
} # End of compress_pdf_in_parallel

# A rename within one filesystem is atomic: a reader sees either the complete old
# file or the complete new file, never a half-written one. The temporary file is
# placed inside .git because that is normally on the same filesystem as the
# repository and Git ignores it.
function replace_original_atomically() { # Replaces a PDF with its compressed version in one rename; returns 1 and leaves the original untouched if anything goes wrong
	local compressed_file="$1" target_pdf="$2" expected_signature="$3" staging_file                   # The new content, the file it replaces and the time+size the original had when compression began
	staging_file=$(mktemp "${ATOMIC_STAGING_DIRECTORY}/replace.XXXXXX") || return 1                   # A unique file next to the Git data, which is normally on the repository's filesystem
	if [[ "$(stat -c %d -- "$ATOMIC_STAGING_DIRECTORY")" != "$(stat -c %d -- "$target_pdf")" ]]; then # Different device numbers mean different filesystems
		log_message WARN "'${target_pdf}' is on another filesystem than the Git folder; the replacement will not be atomic." # A rename across filesystems is a copy
	fi                                                                                                          # End of the filesystem check
	if ! cp -- "$compressed_file" "$staging_file" || ! chmod --reference="$target_pdf" -- "$staging_file"; then # Prepare the new file with the original's permissions
		log_message WARN "REPLACE FAILED '${target_pdf}': could not prepare the new file; the original was not modified" # Explain what happened
		rm -f -- "$staging_file"                                                                                         # Remove the half-written copy
		return 1                                                                                                         # The caller keeps the original
	fi                                                                                                # End of the preparation
	if [[ "$(stat -c '%Y %s' -- "$target_pdf" 2>/dev/null || true)" != "$expected_signature" ]]; then # Last check: the original must still be exactly what was compressed
		log_message WARN "REPLACE SKIPPED '${target_pdf}': the original changed in the meantime; it was not modified" # Explain what happened
		rm -f -- "$staging_file"                                                                                      # Discard the prepared file
		return 1                                                                                                      # The caller keeps the original
	fi                                                # End of the last check
	if ! mv -f -- "$staging_file" "$target_pdf"; then # The only step that touches the original: one rename
		log_message WARN "REPLACE FAILED '${target_pdf}': rename failed; the original was not modified" # A failed rename leaves the original as it was
		rm -f -- "$staging_file"                                                                        # Discard the prepared file
		return 1                                                                                        # The caller keeps the original
	fi # End of the rename
} # End of replace_original_atomically

# Flow for one PDF:
#   copy -> validate -> (parallel workflow if large, else single Ghostscript run)
#   -> check the original did not change meanwhile -> replace it if the result is
#   valid and smaller -> enforce the GitHub size limit -> git add.
# If the parallel workflow fails, the single-process workflow is used as a fallback.
function compress_and_stage_pdf() { # Compresses one PDF, replaces it only if smaller, then stages it
	local pdf_path="$1" position_text="$2"                                                              # The PDF path and a progress label such as [3/57]
	local temporary_input="${WORK_DIRECTORY}/input.pdf" temporary_output="${WORK_DIRECTORY}/output.pdf" # Work on copies inside the private temporary folder
	local original_size original_signature compressed_size final_size                                   # Variables for sizes and the change-detection value
	local page_count="" used_parallel=0 output_is_usable=1 gs_exit_code=0 verdict=0                     # Page count, strategy flag, validation results and Ghostscript status

	original_size=$(stat -c %s -- "$pdf_path")                                                       # %s is the size in bytes before compression
	original_signature=$(stat -c '%Y %s' -- "$pdf_path")                                             # Time and size together reveal later whether the file was replaced
	log_message INFO "COMPRESSING ${position_text} '${pdf_path}' ($(format_bytes "$original_size"))" # Announce the file and its size
	cp -- "$pdf_path" "$temporary_input"                                                             # Copy the PDF so Ghostscript never reads the live file
	rm -f -- "$temporary_output"                                                                     # Delete any output left from an earlier run

	validate_source_pdf "$temporary_input" "$pdf_path" || verdict=$? # Check the copy before any split or compression
	if ((verdict != 0)); then                                        # Damaged or unreadable
		rm -f -- "$temporary_input"                                     # Remove the copy
		handle_invalid_pdf "$pdf_path" "$original_signature" "$verdict" # Delete, restore or remember it
		return 0                                                        # Not compressed or staged
	fi                                               # End of the validity check
	page_count=$(count_pdf_pages "$temporary_input") # Page count of the valid PDF

	if [[ $page_count -gt $PARALLEL_COMPRESSION_CHUNK_PAGES ]]; then # More pages than one block: split it and compress the blocks in parallel
		if compress_pdf_in_parallel "$pdf_path" "$temporary_input" "$temporary_output" "$page_count"; then # Split, compress, merge, validate
			used_parallel=1 # The output is already validated
		else # Any problem in the parallel workflow
			log_message WARN "'${pdf_path}': parallel compression failed; falling back to single-process compression" # Say what happens next
			rm -f -- "$temporary_output"                                                                              # Remove any partial result
		fi # End of the parallel attempt
	fi # End of the strategy choice

	if [[ $used_parallel -eq 0 ]]; then # Small PDF or failed parallel attempt: the original single-process workflow
		run_logged_command "ghostscript ${pdf_path}" "$GHOSTSCRIPT_TIMEOUT_SECONDS" gs "${GHOSTSCRIPT_OPTIONS[@]}" -sOutputFile="$temporary_output" "$temporary_input" || gs_exit_code=$? # Run Ghostscript with a time limit
		if ((gs_exit_code != 0)); then                                                                                                                                                    # Failure or timeout
			log_message WARN "'${pdf_path}': Ghostscript failed or timed out (exit ${gs_exit_code}); keeping the original"
			output_is_usable=0
		elif [[ ! -s "$temporary_output" ]]; then # Missing or empty output
			log_message WARN "'${pdf_path}': Ghostscript produced an empty file; keeping the original"
			output_is_usable=0
		elif ! validate_compressed_pdf "$temporary_output" "$page_count"; then # Check the result like a merged one
			output_is_usable=0 # Do not use it; the original stays
		fi # End of the validation
	fi # End of the single-process workflow

	if [[ "$(stat -c '%Y %s' -- "$pdf_path" 2>/dev/null || true)" != "$original_signature" ]]; then # Compare the current time and size with those recorded before compression
		log_message WARN "'${pdf_path}' changed during compression; it will be handled later." # The file was changed, so the compressed version is out of date
		rm -f -- "$temporary_input" "$temporary_output"                                        # Remove both temporary files
		return 0                                                                               # Leave the PDF for a later cycle
	fi # End of the change check

	compressed_size=$(stat -c %s -- "$temporary_output" 2>/dev/null || echo 0) # Size of the compressed result
	TOTAL_BYTES_BEFORE=$((TOTAL_BYTES_BEFORE + original_size))                 # Add the original size to the running total
	# Final page check: the ORIGINAL file and the finished compressed file must have the same number of pages.
	if [[ $output_is_usable -eq 1 ]]; then # Only needed while the output is still usable
		local original_pages compressed_pages                                                        # Page counts read directly from the two files
		original_pages=$(count_pdf_pages "$pdf_path") || original_pages="unreadable"                 # Count the pages of the original file on disk
		compressed_pages=$(count_pdf_pages "$temporary_output") || compressed_pages="unreadable"     # Count the pages of the final compressed (merged) file
		if [[ "$original_pages" == "$compressed_pages" && "$original_pages" != "unreadable" ]]; then # Equal and readable
			log_message INFO "PAGE CHECK OK '${pdf_path}': original ${original_pages} pages = compressed ${compressed_pages} pages" # Report the match
		else # Different or unreadable
			log_message WARN "PAGE CHECK FAILED '${pdf_path}': original ${original_pages} pages, compressed ${compressed_pages} pages; the original will be kept" # Report the mismatch
			output_is_usable=0                                                                                                                                    # Never replace the original with a file that has a different page count
		fi # End of the comparison
	fi # End of the final page check

	local replaced=0                                                              # Becomes 1 only when the original was really replaced
	if [[ $output_is_usable -eq 1 && $compressed_size -lt $original_size ]]; then # Replace only when the result is valid, complete and smaller
		if replace_original_atomically "$temporary_output" "$pdf_path" "$original_signature"; then replaced=1; else output_is_usable=2; fi # Replace the original in one rename; 2 marks a failed replacement
	fi                             # End of the replacement attempt
	if [[ $replaced -eq 1 ]]; then # The original now holds the compressed content
		TOTAL_PDFS_COMPRESSED=$((TOTAL_PDFS_COMPRESSED + 1))                                                                # Count a successful compression
		TOTAL_PDFS_PARALLEL=$((TOTAL_PDFS_PARALLEL + used_parallel))                                                        # Count it as parallel when the chunked workflow produced it
		TOTAL_BYTES_AFTER=$((TOTAL_BYTES_AFTER + compressed_size))                                                          # Add the new size to the total
		log_message INFO "COMPRESSED '${pdf_path}': $(format_bytes "$original_size") -> $(format_bytes "$compressed_size")" # Log the size before and after
	else # Compression failed validation or did not reduce the size
		TOTAL_PDFS_KEPT_ORIGINAL=$((TOTAL_PDFS_KEPT_ORIGINAL + 1)) # Count the file as kept
		TOTAL_BYTES_AFTER=$((TOTAL_BYTES_AFTER + original_size))   # Add its unchanged size to the total
		if [[ $output_is_usable -eq 0 ]]; then                     # Which reason applies?
			log_message WARN "KEPT ORIGINAL '${pdf_path}': compressed copy failed validation" # Explain that the original stays
		elif [[ $output_is_usable -eq 2 ]]; then # The replacement step did not complete
			log_message WARN "KEPT ORIGINAL '${pdf_path}': replacement did not complete" # Explain that the original stays
		else # The result was valid but not smaller
			log_message INFO "KEPT ORIGINAL '${pdf_path}': compressed copy was not smaller" # Explain that the original stays
		fi # End of the reason
	fi                                              # End of the size comparison
	rm -f -- "$temporary_input" "$temporary_output" # Remove whatever temporary files remain

	final_size=$(stat -c %s -- "$pdf_path")               # Size of the file that would be committed
	if [[ $final_size -gt $GITHUB_MAX_FILE_BYTES ]]; then # Check it against GitHub's limit
		exclude_oversized_file "$pdf_path"                          # Exclude it from Git
		TOTAL_PDFS_OVERSIZED=$((TOTAL_PDFS_OVERSIZED + 1))          # Count an oversized PDF
		INVALID_PDFS["$pdf_path"]=$(stat -c '%Y %s' -- "$pdf_path") # Skip it until it changes (ignore rules do not cover tracked files)
		INVALID_DUE["$pdf_path"]=0                                  # Never delete it
		return 0                                                    # Return without staging it
	fi # End of the limit check

	run_logged_command "git-add" "$GIT_LOCAL_TIMEOUT_SECONDS" git --literal-pathspecs add --verbose -- "$pdf_path" || fail_and_exit "Failed to stage '${pdf_path}'." # git add marks the file as processed; --literal-pathspecs treats characters like * as ordinary text
	STAGED_BYTES=$((STAGED_BYTES + final_size))                                                                                                                      # Add its size to the batch total
} # End of compress_and_stage_pdf

function compress_pending_pdfs() { # Phase 1: compress and stage PDFs until the batch is full
	local room_in_batch pdf_path pdf_index=0 pdf_total pending_pdfs=() # Variables for the room left, the progress counter and the queue
	room_in_batch=$((MAX_BATCH_SIZE - $(count_staged_files)))          # Room left is the file limit minus files already staged
	[[ $room_in_batch -gt 0 ]] || return 0                             # Nothing to do if the batch is full

	mapfile -d '' -t pending_pdfs < <(list_pdfs_to_compress "$room_in_batch" || true) # mapfile reads the NUL-separated list into an array
	pdf_total=${#pending_pdfs[@]}                                                     # ${#array[@]} is the number of entries
	[[ $pdf_total -gt 0 ]] || return 0                                                # Return if no PDF is ready
	log_message INFO "Found ${pdf_total} PDF(s) to compress."                         # Report how many were found
	verify_free_disk_space                                                            # Check space before heavy work
	STAGED_BYTES=$(count_staged_bytes)                                                # Start from the actual staged size

	for pdf_path in "${pending_pdfs[@]}"; do # Process the PDFs one by one
		pdf_index=$((pdf_index + 1))                      # Advance the progress counter
		if [[ $STAGED_BYTES -ge $MAX_BATCH_BYTES ]]; then # Stop adding once the byte limit is reached
			log_message INFO "Batch size limit reached; the rest waits for the next batch." # Explain why the rest will wait
			break                                                                           # break leaves the loop
		fi                                                               # End of the byte check
		[[ -f "$pdf_path" ]] || continue                                 # Skip a file that has disappeared since it was listed
		pdf_is_finished_downloading "$pdf_path" || continue              # Check again, because a new download may have started
		compress_and_stage_pdf "$pdf_path" "[${pdf_index}/${pdf_total}]" # Compress and stage this PDF
	done # End of the PDF loop
} # End of compress_pending_pdfs

# ---------------- Phase 2: Batch Push ----------------

function refresh_batch_counters() { # Refreshes the three numbers used to decide on a push
	STAGED_FILE_COUNT=$(count_staged_files)                                                                                    # Count the staged files
	STAGED_BYTES=$(count_staged_bytes)                                                                                         # Total their sizes
	SECONDS_SINCE_LAST_PUSH=$(($(date +%s) - LAST_PUSH_EPOCH))                                                                 # Current time minus the time of the last push
	log_message TRACE "Status: ${STAGED_FILE_COUNT} files, ${STAGED_BYTES} bytes, ${SECONDS_SINCE_LAST_PUSH}s since last push" # Record the figures at the most detailed level
} # End of refresh_batch_counters

function batch_is_ready() { # Returns success if any one of the three push limits is reached
	if [[ $STAGED_FILE_COUNT -ge $MAX_BATCH_SIZE ]]; then # First limit: number of files
		log_message INFO "Push trigger: ${STAGED_FILE_COUNT} files staged." # Say that the file count triggered the push
	elif [[ $STAGED_BYTES -ge $MAX_BATCH_BYTES ]]; then # Second limit: total size
		log_message INFO "Push trigger: ${STAGED_BYTES} bytes staged." # Say that the size triggered the push
	elif [[ $SECONDS_SINCE_LAST_PUSH -ge $MAX_SECONDS_BETWEEN_PUSHES ]]; then # Third limit: elapsed time
		log_message INFO "Push trigger: ${SECONDS_SINCE_LAST_PUSH}s since last push." # Say that the timer triggered the push
	else # No limit has been reached
		return 1 # Return 1, meaning do not push yet
	fi # End of the three tests
} # End of batch_is_ready

function stage_other_changed_files() { # Stages everything that is not a new or modified PDF
	local room_in_batch room_bytes other_files=()                                                     # Variables for the limits and the list
	room_in_batch=$((MAX_BATCH_SIZE - $(count_staged_files)))                                         # How many more files fit
	[[ $room_in_batch -gt 0 ]] || return 0                                                            # Return if there is no room
	room_bytes=$((MAX_BATCH_BYTES - $(count_staged_bytes)))                                           # How many more bytes fit
	mapfile -d '' -t other_files < <(list_other_changed_files "$room_in_batch" "$room_bytes" || true) # Load the accepted paths into an array
	[[ ${#other_files[@]} -gt 0 ]] || return 0                                                        # Return if there is nothing to add

	log_message INFO "Staging ${#other_files[@]} non-PDF change(s)..."                                                                                                                                   # Report how many changes are being staged
	printf '%s\0' "${other_files[@]}" | run_logged_command "git-add" "$GIT_LOCAL_TIMEOUT_SECONDS" xargs -0 git --literal-pathspecs add --verbose -- || fail_and_exit "Failed to stage additional files." # xargs -0 passes the NUL-separated names to git add safely; any failure stops the script
} # End of stage_other_changed_files

function commit_staged_batch() { # Records the staged files as one commit
	local commit_message                                                                                                               # Holds the commit message
	commit_message="Auto-sync commit ($(count_staged_files) files) - $(date -u +'%Y-%m-%d %H:%M:%S UTC')"                              # The message contains the file count and the current UTC time
	git diff --cached --name-status --no-renames | relay_output_to_log DEBUG "commit-file"                                             # List each file with A (added), M (modified) or D (deleted)
	run_logged_command "git-commit" "$GIT_LOCAL_TIMEOUT_SECONDS" git commit -m "$commit_message" || fail_and_exit "Git commit failed." # Create the commit, and stop the script if that fails
} # End of commit_staged_batch

function rebase_is_in_progress() { # Detects a rebase that stopped part-way, usually because of a conflict
	[[ -d "$(git rev-parse --git-path rebase-merge)" || -d "$(git rev-parse --git-path rebase-apply)" ]] # Git keeps one of these folders while a rebase is unfinished
} # End of rebase_is_in_progress

function pull_and_push_once() { # One attempt to synchronise with the remote
	run_logged_command "git-pull" "$GIT_NETWORK_TIMEOUT_SECONDS" git pull --verbose --progress --rebase --autostash || return 1                           # Fetch and replay local commits on top; --autostash temporarily sets aside uncommitted changes
	[[ -z "$(git ls-files --unmerged)" ]] || fail_and_exit "Unmerged files after pull (your changes are also in 'git stash list'); resolve them by hand." # git pull succeeds even when restoring the stash conflicts
	run_logged_command "git-push" "$GIT_NETWORK_TIMEOUT_SECONDS" git push --verbose --progress                                                            # Upload the commits; this result becomes the function's result
} # End of pull_and_push_once

function sync_with_remote() { # Repeats pull and push until both succeed
	local attempt=0 delay=$NETWORK_RETRY_DELAY_SECONDS # Attempt counter and first pause
	while true; do                                     # Loop until success or a fatal condition
		attempt=$((attempt + 1))    # Count this attempt
		if pull_and_push_once; then # Try to pull and push
			return 0 # Both worked, so leave
		fi                             # End of the success check
		if rebase_is_in_progress; then # A conflict cannot be fixed by retrying
			git rebase --abort || true                                               # Return the repository to its state before the rebase
			fail_and_exit "Rebase conflict while pulling; a person must resolve it." # Stop so a person can resolve the conflict
		fi                                                                       # End of the conflict check
		log_message WARN "Pull/push failed (attempt ${attempt})."                # Any other failure is treated as temporary
		if ((NETWORK_MAX_ATTEMPTS > 0 && attempt >= NETWORK_MAX_ATTEMPTS)); then # Check the attempt limit, if one is set
			fail_and_exit "Pull/push still failing after ${attempt} attempts." # Stop after too many failures
		fi                                 # End of the limit check
		wait_before_retry "$delay"         # Pause before retrying
		delay=$(next_retry_delay "$delay") # Lengthen the next pause
	done # End of the retry loop
} # End of sync_with_remote

function push_batch() { # Phase 2: commit the batch and upload it
	local staged_file_count batch_bytes started_epoch # Variables for the batch count, size and start time
	stage_other_changed_files                         # Use any remaining room for other files
	staged_file_count=$(count_staged_files)           # Count what will be committed
	if [[ $staged_file_count -eq 0 ]]; then           # The timer can fire when nothing has changed
		log_message INFO "Nothing staged; resetting the push timer." # Explain that there is nothing to push
		LAST_PUSH_EPOCH=$(date +%s)                                  # Restart the timer so this does not repeat every cycle
		return 0                                                     # Leave without committing
	fi                                                                                                         # End of the empty-batch check
	batch_bytes=$(count_staged_bytes)                                                                          # Measure the batch before committing
	started_epoch=$(date +%s)                                                                                  # Record when the upload began
	log_message INFO "PUSH STARTING: ${staged_file_count} file(s), $(format_bytes "$batch_bytes")"             # Announce the size of the batch
	commit_staged_batch                                                                                        # Commit once, so retries do not create duplicate commits
	sync_with_remote                                                                                           # Pull and push, with retries
	TOTAL_PUSHES=$((TOTAL_PUSHES + 1))                                                                         # Count this push
	TOTAL_FILES_PUSHED=$((TOTAL_FILES_PUSHED + staged_file_count))                                             # Add its files to the total
	TOTAL_BYTES_PUSHED=$((TOTAL_BYTES_PUSHED + batch_bytes))                                                   # Add its bytes to the total
	LAST_PUSH_EPOCH=$(date +%s)                                                                                # Restart the 12-hour timer
	log_message SUCCESS "PUSH COMPLETE: ${staged_file_count} file(s) in $((LAST_PUSH_EPOCH - started_epoch))s" # Report success and the time taken
	log_statistics                                                                                             # Show the updated totals
} # End of push_batch

# ---------------- Main ----------------

function main() { # The function that runs everything in order
	reject_arguments "$@"                                                          # "$@" passes all script arguments to the check
	apply_options                                                                  # Load and validate the settings first
	enable_shell_trace_if_requested                                                # Enable tracing early if asked
	log_message INFO "Auto git sync starting."                                     # First log message
	verify_dependencies                                                            # Stop now if a program is missing
	acquire_single_instance_lock                                                   # Make sure no other copy is running
	enter_repository_root                                                          # Move into the repository
	prepare_atomic_staging_directory                                               # Create the folder used for atomic PDF replacement
	verify_remote_access                                                           # Test the connection before doing any work
	prepare_work_directory                                                         # Create the scratch folder
	build_ghostscript_options                                                      # Prepare the Ghostscript options shared by all compression
	start_following_extra_logs                                                     # Start showing other logs, if any
	log_all_options                                                                # Print the settings
	log_environment_report                                                         # Print system and repository details
	verify_free_disk_space                                                         # Check disk space once before starting
	if [[ $(git rev-list --count '@{u}..HEAD') -gt 0 ]]; then sync_with_remote; fi # Push commits left over from an earlier run
	STARTED_EPOCH=$(date +%s)                                                      # Mark the start of monitoring
	LAST_PUSH_EPOCH=$STARTED_EPOCH                                                 # Start the 12-hour push timer
	LAST_HEARTBEAT_EPOCH=$STARTED_EPOCH                                            # Start the status-line timer

	while true; do # The main loop runs until the script is stopped or fails
		CYCLE_NUMBER=$((CYCLE_NUMBER + 1)) # Count this pass
		compress_pending_pdfs              # Step 1: compress and stage ready PDFs
		stage_other_changed_files          # Step 2: stage all other changes
		refresh_batch_counters             # Step 3: update the counts
		if batch_is_ready; then            # Step 4: has any push limit been reached?
			push_batch # If so, commit and upload
		fi                                       # End of the push decision
		log_heartbeat_if_due                     # Print a status line when one is due
		sleep "${CHECK_INTERVAL_SECONDS}" 9>&- & # Sleep in the background between passes; 9>&- stops sleep from keeping the lock
		wait "$!" || true                        # Wait for it; a stop signal ends the wait at once
	done # End of the main loop
} # End of main

main "$@" # Start the program, passing along any arguments
