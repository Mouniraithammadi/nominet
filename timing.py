import datetime
import time
import threading
from zoneinfo import ZoneInfo

def worker(thread_id):
    """Example worker function that will be run in each thread"""
    print(f"Thread {thread_id} started at {datetime.datetime.now(ZoneInfo('UTC'))}")
    # Add your actual task here
    time.sleep(2)  # Simulate work
    print(f"Thread {thread_id} completed")

def countdown(target_datetime):
    """Display countdown to target datetime"""
    while True:
        now = datetime.datetime.now(ZoneInfo('UTC'))
        if now >= target_datetime:
            break
            
        remaining = target_datetime - now
        days = remaining.days
        hours, remainder = divmod(remaining.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        print(f"Countdown: {days}d {hours}h {minutes}m {seconds}s", end='\r')
        time.sleep(1)
    
    print("\nTarget time reached! Launching threads...")

def launch_threads(num_threads, duration=60):
    """Launch multiple threads for the specified duration"""
    end_time = datetime.datetime.now(ZoneInfo('UTC')) + datetime.timedelta(seconds=duration)
    thread_id = 1
    
    while datetime.datetime.now(ZoneInfo('UTC')) < end_time:
        # Launch a batch of threads
        threads = []
        for i in range(num_threads):
            t = threading.Thread(target=worker, args=(thread_id,))
            threads.append(t)
            t.start()
            thread_id += 1
        
        # Wait for current batch to complete (optional)
        for t in threads:
            t.join()
        
        # Small delay between batches
        time.sleep(0.1)
    
    print(f"Thread launching completed. Total threads launched: {thread_id - 1}")

def main():
    # Get target datetime from user
    time_str = input("Enter target datetime (YYYY-MM-DDTHH:MM:SSZ): ").strip()
    
    try:
        target = datetime.datetime.fromisoformat(time_str.replace('Z', '+00:00'))
        target = target.replace(tzinfo=ZoneInfo('UTC'))
    except ValueError as e:
        print(f"Invalid datetime format: {e}")
        return
    
    print(f"Target datetime: {target}")
    
    # Start countdown
    countdown(target)
    
    # Launch threads for 1 minute (60 seconds)
    num_threads = 5  # Number of threads to launch in each batch
    launch_threads(num_threads)

if __name__ == "__main__":
    main()