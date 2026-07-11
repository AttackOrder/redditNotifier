import requests
import feedparser
import time
import dotenv
import os



dotenv.load_dotenv() # load environment variables from .env file
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')


RSS_URL = "https://www.reddit.com/r/costcopm/new.rss" # change this to the RSS feed you want to monitor


HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) costco-monitor/1.0'}
POLL_INTERVAL = 10 # seconds between checks



def send_telegram_alert(post_title, post_url):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    message = f"<b>NEW DROP</b>\n\n\n<a href='{post_url}'>{post_title}</a>" # format as html so it's clickable
    
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False # set to True if you don't want preview of the link
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status() # throws an error if the request fails
        print(f"[{time.strftime('%X')}] TELEGRAM SENT.")
    except Exception as e:
        print(f"Failed to send Telegram alert: {e}")



def monitor_rss():
    print("Started monitoring via RSS")
    seen_posts = set()
    
    try: # initial fetch to populate seen posts
        response = requests.get(RSS_URL, headers=HEADERS)
        feed = feedparser.parse(response.content)
        for entry in feed.entries:
            seen_posts.add(entry.id)
        print(f"Loaded {len(seen_posts)} existing posts. Waiting for new drops...")
    except Exception as e:
        print(f"Initial fetch failed: {e}")

    while True: # run indefinitely
        time.sleep(POLL_INTERVAL)
        
        try:
            response = requests.get(RSS_URL, headers=HEADERS)
            feed = feedparser.parse(response.content)
            
            for entry in reversed(feed.entries): # check from oldest to newest to avoid missing any posts
                if entry.id not in seen_posts:
                    print(f"\n[{time.strftime('%X')}] NEW POST: {entry.title}")

                    if "in stock!" in entry.title.lower(): # if the post title has "in stock!" then send the alert
                        if "silver" not in entry.title.lower(): # if the post title has "silver" in the title, don't send the alert
                            send_telegram_alert(entry.title, entry.link)
                        else:
                            print(f"\n[{time.strftime('%X')}] SILVER POST (NOT SENT): {entry.title}")
                    else:
                        print(f"\n[{time.strftime('%X')}] BAD POST: {entry.title}")
                    
                    seen_posts.add(entry.id) # prevent duplicate notifications
                    
        except Exception as e:
            print(f"Error fetching RSS data: {e}")



if __name__ == "__main__":
    monitor_rss()
