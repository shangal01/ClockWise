from app import create_app
from scheduler import start_scheduler

app = create_app()

# Start the background scheduler for 24-hour appointment reminders
start_scheduler(app)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
