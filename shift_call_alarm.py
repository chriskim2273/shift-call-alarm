import json
import requests
import datetime
import os
import sys
import atexit
from dateutil import parser
import time


# Detect if running on PythonAnywhere
def is_pythonanywhere():
    """Check if the script is running on PythonAnywhere"""
    return 'PYTHONANYWHERE_SITE' in os.environ or 'PYTHONANYWHERE_DOMAIN' in os.environ

# Determine config file path
if is_pythonanywhere():
    dir_path = '/home/chriskim2273/pookie-shift-alarm/' # lol 
else:
    dir_path = ''

config_path = dir_path + 'config.json'

# Lock file configuration
LOCK_FILE = dir_path + 'shift_call_alarm.lock'

def acquire_lock():
    """Acquire a lock to prevent multiple instances from running"""
    try:
        # Check if lock file exists and if the process is still running
        if os.path.exists(LOCK_FILE):
            with open(LOCK_FILE, 'r') as f:
                pid = f.read().strip()
            
            # Check if the process is still running
            try:
                os.kill(int(pid), 0)  # Signal 0 just checks if process exists
                print(f"Another instance is already running (PID: {pid})")
                return False
            except (OSError, ValueError):
                # Process not running, remove stale lock file
                print("Removing stale lock file")
                os.remove(LOCK_FILE)
        
        # Create lock file with current process ID
        with open(LOCK_FILE, 'w') as f:
            f.write(str(os.getpid()))
        
        print(f"Lock acquired (PID: {os.getpid()})")
        return True
        
    except Exception as e:
        print(f"Error acquiring lock: {e}")
        return False

def release_lock():
    """Release the lock file"""
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
            print("Lock released")
    except Exception as e:
        print(f"Error releasing lock: {e}")

# Load configuration
with open(config_path, 'r') as f:
    config = json.load(f)

# Google Calendar configuration
CALENDAR_ID = config['calendar_id']
MINUTES_BEFORE_EVENT = config['minutes_before_event']
TIMEZONE = config['timezone']

# Vapi configuration
VAPI_CONFIGS = config.get('vapi_configs', [])
PHONE_NUMBER = config['phone_number']
CALL_INTERVAL_MINUTES = config['call_interval_minutes']
MAX_CALLS = config['max_calls']
MAX_CALL_DURATION_SECONDS = config.get('max_call_duration_seconds', 10)

# File to store called events
CALLED_EVENTS_FILE = dir_path + 'called_events.json'

def load_called_events():
    """Load events that have already been called"""
    if os.path.exists(CALLED_EVENTS_FILE):
        try:
            with open(CALLED_EVENTS_FILE, 'r') as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def save_called_events(called_events):
    """Save events that have been called"""
    with open(CALLED_EVENTS_FILE, 'w') as f:
        json.dump(list(called_events), f)

def parse_ical_event(ical_content):
    """Parse iCal content and extract events"""
    events = []
    current_event = {}
    
    lines = ical_content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i].strip()
        
        if line == 'BEGIN:VEVENT':
            current_event = {}
        elif line == 'END:VEVENT':
            if current_event:
                events.append(current_event)
            current_event = {}
        elif line.startswith('SUMMARY:'):
            current_event['summary'] = line[8:]
        elif line.startswith('DTSTART:'):
            # Handle both date-only and date-time formats
            date_str = line[8:]
            if len(date_str) == 8:  # Date only (YYYYMMDD)
                # Convert to datetime at midnight
                date_str = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}T00:00:00"
            elif len(date_str) >= 15:  # Date-time format
                # Convert from YYYYMMDDTHHMMSSZ to ISO format
                if 'T' in date_str and 'Z' in date_str:
                    date_str = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}T{date_str[9:11]}:{date_str[11:13]}:{date_str[13:15]}Z"
                elif 'T' in date_str:
                    date_str = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}T{date_str[9:11]}:{date_str[11:13]}:{date_str[13:15]}"
            
            current_event['start'] = {'dateTime': date_str}
        elif line.startswith('UID:'):
            current_event['id'] = line[4:]
        
        i += 1
    
    return events

def get_upcoming_events():
    """Get upcoming events from Google Calendar using iCal format for public calendars"""
    try:
        # Use iCal format for public calendars
        print("Fetching calendar in iCal format...")
        ical_url = f"https://calendar.google.com/calendar/ical/{CALENDAR_ID}/public/basic.ics"
        response = requests.get(ical_url)
        
        if response.status_code == 200:
            print("Successfully fetched calendar in iCal format")
            events = parse_ical_event(response.text)
            
            # Filter for upcoming events only
            import pytz
            tz = pytz.timezone(TIMEZONE)
            now = datetime.datetime.now(tz)
            upcoming_events = []
            
            for event in events:
                if 'start' in event and 'dateTime' in event['start']:
                    try:
                        start_time = parser.parse(event['start']['dateTime'])
                        # If no timezone info, assume it's in the configured timezone
                        if start_time.tzinfo is None:
                            start_time = tz.localize(start_time)
                        
                        # Check if event is in the future
                        if start_time > now:
                            upcoming_events.append(event)
                    except Exception as e:
                        print(f"Error parsing event time: {e}")
                        continue
            
            # Sort by start time
            upcoming_events.sort(key=lambda x: parser.parse(x['start']['dateTime']))
            
            print(f"Found {len(upcoming_events)} upcoming events")
            return upcoming_events
        else:
            print(f"Failed to fetch calendar: {response.status_code}")
            return []
            
    except Exception as e:
        print(f"Error fetching calendar events: {e}")
        return []



def should_call_for_event(event, called_events):
    """Check if we should call for this event (30 minutes before)"""
    try:
        # Skip if event already called
        event_id = event.get('id', '')
        if event_id in called_events:
            return False
            
        # Parse start time
        if 'dateTime' in event['start']:
            start_time_str = event['start']['dateTime']
        elif 'date' in event['start']:
            # All-day event
            start_time_str = event['start']['date']
            # Add time to make it a datetime
            start_time_str += "T00:00:00"
        else:
            return False
            
        start_time = parser.parse(start_time_str)
        
        # Handle timezone
        if start_time.tzinfo is None:
            # For naive datetime, assume it's in the specified timezone
            import pytz
            tz = pytz.timezone(TIMEZONE)
            start_time = tz.localize(start_time)
        
        # Convert to local time for comparison
        now = datetime.datetime.now(start_time.tzinfo)
        print(f"Time Now: {now}")
        time_diff = start_time - now
        
        # Check if within call window (30 minutes before, with 5 minute buffer)
        call_window_start = datetime.timedelta(minutes=MINUTES_BEFORE_EVENT)
        call_window_end = datetime.timedelta(minutes=MINUTES_BEFORE_EVENT - 5)
        
        is_in_window = call_window_end <= time_diff <= call_window_start
        print(f"Event '{event.get('summary', 'Untitled Event')}' time diff: {time_diff}, in window: {is_in_window}")
        
        if is_in_window:
            # Calculate exact minutes before shift
            minutes_before = int(time_diff.total_seconds() / 60)
            return minutes_before
        return False
    except Exception as e:
        print(f"Error parsing event time: {e}")
        return False

def make_call(minutes_before_shift=None):
    """Make a call using Vapi API with fallback to multiple configurations"""
    if not VAPI_CONFIGS:
        print("No Vapi configurations found in config.json. Skipping call.")
        return False
        
    for vapi_config in VAPI_CONFIGS:
        VAPI_API_KEY = vapi_config.get('api_key')
        VAPI_PHONE_NUMBER_ID = vapi_config.get('phone_number_id')
        VAPI_ASSISTANT_ID = vapi_config.get('assistant_id')

        if not VAPI_API_KEY or VAPI_API_KEY == "your_vapi_api_key_here":
            print(f"VAPI_API_KEY not configured for {vapi_config.get('name', 'this config')}. Skipping.")
            continue
            
        if not VAPI_PHONE_NUMBER_ID or VAPI_PHONE_NUMBER_ID == "your_vapi_phone_number_id_here":
            print(f"VAPI_PHONE_NUMBER_ID not configured for {vapi_config.get('name', 'this config')}. Skipping.")
            print(f"You need to add your Vapi phone number ID to config.json for {vapi_config.get('name', 'this config')}")
            continue
            
        url = "https://api.vapi.ai/call"
        headers = {
            "Authorization": f"Bearer {VAPI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Create a custom message with shift timing information
        if minutes_before_shift:
            custom_message = f"You have a shift very soon pookie! You have {minutes_before_shift} minutes to get ready!"
        else:
            custom_message = "You have a shift very soon pookie!"
        
        # Use the correct Vapi API format from the documentation
        data = {
            "assistantId": VAPI_ASSISTANT_ID,
            "phoneNumberId": VAPI_PHONE_NUMBER_ID,
            "customer": {
                "number": PHONE_NUMBER
            },
            "maxDurationSeconds": MAX_CALL_DURATION_SECONDS,
            "assistant": {
                "firstMessage": custom_message
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            if response.status_code in [200, 201]:
                print(f"Call initiated successfully to {PHONE_NUMBER} using assistant {VAPI_ASSISTANT_ID} from {vapi_config.get('name', 'this config')}")
                print(f"Call will ring for up to {MAX_CALL_DURATION_SECONDS} seconds")
                print(f"Message: {custom_message}")
                return True
            else:
                print(f"Failed to initiate call: {response.status_code} - {response.text} for {vapi_config.get('name', 'this config')}")
                print(f"Attempting next Vapi config...")
        except Exception as e:
            print(f"Error making call for {vapi_config.get('name', 'this config')}: {e}")
            print(f"Attempting next Vapi config...")
    
    print("All Vapi configurations failed. Unable to make call.")
    return False

def call_until_answered(minutes_before_shift=None):
    """Make calls every 5 minutes until answered (max 5 calls)"""
    if not VAPI_CONFIGS:
        print("No Vapi configurations found in config.json. Would make calls in production.")
        return True  # Simulate success for testing
        
    for i in range(MAX_CALLS):
        print(f"Making call attempt {i+1}/{MAX_CALLS}")
        if make_call(minutes_before_shift):
            return True
        if i < MAX_CALLS - 1:  # Don't wait after the last call
            print(f"Waiting {CALL_INTERVAL_MINUTES} minutes before next call...")
            time.sleep(CALL_INTERVAL_MINUTES * 60)
    return False

def test_call():
    """Test the calling functionality"""
    print("=" * 50)
    print("Testing Vapi Call Integration...")
    print("=" * 50)
    
    print(f"Phone Number: {PHONE_NUMBER}")
    if VAPI_CONFIGS:
        print("Vapi Configurations:")
        for i, vapi_config in enumerate(VAPI_CONFIGS):
            print(f"  {i+1}. {vapi_config.get('name', 'Default')}")
            api_key = vapi_config.get('api_key')
            if api_key and api_key != "your_vapi_api_key_here":
                print(f"     API Key: {api_key[:8]}...{api_key[-4:] if len(api_key) > 12 else '***'}")
            else:
                print(f"     API Key: Not configured")
    else:
        print("No Vapi configurations found in config.json.")
    print(f"Max Call Duration: {MAX_CALL_DURATION_SECONDS} seconds")
    
    print("\nInitiating test call...")
    if make_call():
        print("✅ Test call initiated successfully!")
        print("Check your phone for the incoming call.")
    else:
        print("❌ Test call failed!")
    
    print("=" * 50)

def main():
    """Main function to check events and make calls"""
    
    # Acquire lock
    if not acquire_lock():
        sys.exit(1)
        
    # Register cleanup function to ensure lock is released
    atexit.register(release_lock)
    
    try:
        # Check if test mode is requested
        if len(sys.argv) > 1:
            if sys.argv[1] == "--test":
                test_call()
                return
            elif sys.argv[1] in ["--help", "-h", "help"]:
                print("Shift Call Alarm - Usage:")
                print("  python shift_call_alarm.py          - Check calendar and make calls for upcoming events")
                print("  python shift_call_alarm.py --test   - Test the calling functionality")
                print("  python shift_call_alarm.py --help   - Show this help message")
                return
            else:
                print(f"Unknown argument: {sys.argv[1]}")
                print("Use --help for usage information")
                return
        
        print("=" * 50)
        print("Shift Call Alarm - Checking for upcoming events...")
        print("=" * 50)
        
        # Load events that have already been called
        called_events = load_called_events()
        print(f"Loaded {len(called_events)} previously called events")
        
        events = get_upcoming_events()
        
        if not events:
            print("No upcoming events found.")
            return
        
        print(f"Found {len(events)} events to check")
        
        call_made = False
        for event in events:
            if 'start' in event:
                event_summary = event.get('summary', 'Untitled Event')
                print(f"\nChecking event: {event_summary}")
                
                minutes_before_shift = should_call_for_event(event, called_events)
                if minutes_before_shift:
                    print(f"Making call for event: {event_summary} (will ring in {minutes_before_shift} minutes)")
                    if call_until_answered(minutes_before_shift):
                        # Mark event as called
                        called_events.add(event.get('id', ''))
                        save_called_events(called_events)
                        print(f"Event marked as called: {event_summary}")
                        call_made = True
                        break
                else:
                    print(f"Not time to call for event: {event_summary}")
            else:
                print("Skipping event without start time")
        
        if not call_made:
            print("\nNo calls were made.")
        
        print("=" * 50)
        print("Shift Call Alarm - Completed")
        print("=" * 50)
        
    finally:
        # Ensure lock is released
        release_lock()

if __name__ == "__main__":
    main()