# Shift Call Alarm

A Python script that automatically monitors Google Calendar for upcoming shifts and makes phone calls as reminders using the Vapi API. Perfect for healthcare workers, emergency responders, or anyone who needs reliable shift reminders.

## Features

- **Automatic Calendar Monitoring**: Checks Google Calendar every 5 minutes for upcoming events
- **Smart Call Timing**: Initiates calls 30 minutes before each shift/event
- **Retry Logic**: Makes up to 5 call attempts if not answered, with 5-minute intervals
- **Duplicate Prevention**: Tracks called events to avoid duplicate calls
- **PythonAnywhere Ready**: Automatically detects and adapts to PythonAnywhere environment
- **Flexible Configuration**: Easy-to-modify settings for timing, phone numbers, and API keys

## Prerequisites

- Python 3.7 or higher
- Google Calendar with public access (or Google Cloud API credentials)
- Vapi API account and API key
- Phone number for receiving calls

## Installation

1. **Clone or download the repository:**
   ```bash
   git clone <repository-url>
   cd shift-call-alarm
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up your configuration:**
   - Copy `config.json.example` to `config.json`
   - Update `config.json` with your actual settings
   - See Configuration section below for details

## Configuration

1. **Copy the example configuration:**
   ```bash
   cp config.json.example config.json
   ```

2. **Update `config.json` with your actual settings:**

```json
{
  "calendar_id": "your_calendar_id@group.calendar.google.com",
  "minutes_before_event": 30,
  "timezone": "America/New_York",
  "vapi_api_key": "your_vapi_api_key_here",
  "phone_number": "+1234567890",
  "vapi_phone_number_id": "your_vapi_phone_number_id",
  "vapi_assistant_id": "your_vapi_assistant_id",
  "call_interval_minutes": 5,
  "max_calls": 5,
  "max_call_duration_seconds": 10
}
```

### Configuration Options

| Setting | Description | Default |
|---------|-------------|---------|
| `calendar_id` | Your Google Calendar ID (found in calendar settings) | Required |
| `minutes_before_event` | How many minutes before an event to make the call | 30 |
| `timezone` | Your timezone (e.g., "America/New_York", "Europe/London") | Required |
| `vapi_api_key` | Your Vapi API key from the Vapi dashboard | Required |
| `phone_number` | Phone number to receive calls (include country code) | Required |
| `vapi_phone_number_id` | Vapi phone number ID for making outbound calls | Required |
| `vapi_assistant_id` | Vapi assistant ID that will handle the call | Required |
| `call_interval_minutes` | Minutes between retry attempts | 5 |
| `max_calls` | Maximum number of call attempts per event | 5 |
| `max_call_duration_seconds` | Maximum call duration in seconds | 10 |

## Google Calendar Setup

### Option 1: Public Calendar (Simplest)
1. Go to your Google Calendar settings
2. Find your calendar in the left sidebar
3. Click the three dots → "Settings and sharing"
4. Under "Access permissions", check "Make available to public"
5. Copy the "Public URL" - the calendar ID is the long string before `/public/basic.ics`

### Option 2: Google Cloud API (More Secure)
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Calendar API
4. Create credentials (API key or OAuth client)
5. Update the script with your credentials

## Vapi Setup

1. **Create a Vapi account** at [vapi.ai](https://vapi.ai)
2. **Get your API key** from the dashboard
3. **Create a phone number** for making outbound calls
4. **Create an assistant** that will handle the call logic
5. **Note down the IDs** for your configuration

## Usage

### Basic Usage
```bash
# Check calendar and make calls for upcoming events
python shift_call_alarm.py

# Test the calling functionality
python shift_call_alarm.py --test

# Show help
python shift_call_alarm.py --help
```

### Scheduling (Production)

#### Windows Task Scheduler
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to every 5 minutes
4. Action: Start a program
5. Program: `python`
6. Arguments: `C:\path\to\shift_call_alarm.py`

#### Linux/macOS Cron
```bash
# Edit crontab
crontab -e

# Add this line to run every 5 minutes
*/5 * * * * /usr/bin/python3 /path/to/shift_call_alarm.py
```

#### PythonAnywhere
1. Upload your files to PythonAnywhere
2. The script automatically detects PythonAnywhere and uses the correct paths
3. Set up a scheduled task in PythonAnywhere's Tasks tab
4. Command: `python3 /home/chriskim2273/pookie-shift-alarm/shift_call_alarm.py`
5. Schedule: Every 5 minutes

## How It Works

1. **Calendar Check**: Script fetches upcoming events from Google Calendar
2. **Event Filtering**: Identifies events within the call window (30 minutes before)
3. **Call Initiation**: Makes a phone call using Vapi API
4. **Retry Logic**: If unanswered, retries every 5 minutes up to 5 times
5. **Tracking**: Records called events to prevent duplicates
6. **Logging**: Provides detailed console output for monitoring

## File Structure

```
shift-call-alarm/
├── shift_call_alarm.py    # Main script
├── config.json.example    # Example configuration file
├── requirements.txt       # Python dependencies
├── called_events.json     # Auto-generated tracking file
├── README.md             # This file
└── test_calendar.py      # Calendar testing utility
```

**Note:** `config.json` is not included in the repository (it's in `.gitignore`) because it contains sensitive information like API keys. You need to create your own `config.json` by copying `config.json.example`.

## Troubleshooting

### Common Issues

**"Failed to fetch calendar"**
- Check if your calendar is public
- Verify the calendar ID in config.json
- Ensure internet connectivity

**"VAPI_API_KEY not configured"**
- Copy `config.json.example` to `config.json` if you haven't already
- Add your Vapi API key to config.json
- Verify the key is correct and active

**"Phone number ID not configured"**
- Copy `config.json.example` to `config.json` if you haven't already
- Add your Vapi phone number ID to config.json
- Ensure the phone number is active in Vapi

**Script not detecting PythonAnywhere**
- The script checks for `PYTHONANYWHERE_SITE` or `PYTHONANYWHERE_DOMAIN` environment variables
- These are automatically set on PythonAnywhere

### Testing

Use the test mode to verify your setup:
```bash
python shift_call_alarm.py --test
```

This will:
- Display your current configuration
- Test the Vapi API connection
- Make a test call to verify everything works

## Security Notes

- Keep your API keys secure and never commit them to version control
- Use environment variables for sensitive data in production
- Regularly rotate your API keys
- Monitor your Vapi usage to avoid unexpected charges

## Support

For issues related to:
- **Google Calendar**: Check Google's API documentation
- **Vapi**: Contact Vapi support or check their documentation
- **Script functionality**: Check the console output for error messages

## License

This project is open source. Feel free to modify and distribute according to your needs.

## Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.