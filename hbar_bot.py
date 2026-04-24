import os
import time
import requests
from datetime import datetime
from telegram import Bot
from telegram.error import TelegramError
from PIL import Image, ImageDraw, ImageFont
import io

class HBARPriceBot:
    def __init__(self, bot_token, channel_id):
        """HBAR Price Alert Bot with Image Generation"""
        self.bot = Bot(token=bot_token)
        self.channel_id = channel_id
        self.last_posted_price = None
        self.price_threshold = 0.01  # Post on every $0.01 change
        
    def get_hbar_price(self):
        """Fetch current HBAR price from CoinGecko with 1h and 24h changes"""
        try:
            url = "https://api.coingecko.com/api/v3/coins/hedera-hashgraph"
            params = {
                'localization': 'false',
                'tickers': 'false',
                'market_data': 'true',
                'community_data': 'false',
                'developer_data': 'false'
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            market_data = data['market_data']
            
            return {
                'price': market_data['current_price']['usd'],
                'change_1h': market_data['price_change_percentage_1h_in_currency'].get('usd', 0),
                'change_24h': market_data['price_change_percentage_24h'],
                'volume_24h': market_data['total_volume']['usd'],
                'market_cap': market_data['market_cap']['usd']
            }
        except Exception as e:
            print(f"Error fetching price: {e}")
            return None
    
    def create_price_image(self, price_data, price_change):
        """Create a beautiful price alert image"""
        # Image dimensions
        width = 800
        height = 500
        
        # Determine if price went up or down
        is_up = price_change >= 0
        
        # Color scheme
        if is_up:
            bg_color = (16, 185, 129)  # Green
            accent_color = (5, 150, 105)
            text_color = (255, 255, 255)
            status_text = "UP"
        else:
            bg_color = (239, 68, 68)  # Red
            accent_color = (220, 38, 38)
            text_color = (255, 255, 255)
            status_text = "DOWN"
        
        # Create image
        img = Image.new('RGB', (width, height), bg_color)
        draw = ImageDraw.Draw(img)
        
        # Try to use better fonts, fall back to default if not available
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
            price_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80)
            label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
            value_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
            small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        except:
            # Fallback to default font
            title_font = ImageFont.load_default()
            price_font = ImageFont.load_default()
            label_font = ImageFont.load_default()
            value_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Draw header
        draw.text((400, 30), "HBAR PRICE ALERT", font=title_font, fill=text_color, anchor="mm")
        
        # Draw status badge
        badge_width = 120
        badge_height = 50
        badge_x = (width - badge_width) // 2
        badge_y = 90
        draw.rounded_rectangle(
            [(badge_x, badge_y), (badge_x + badge_width, badge_y + badge_height)],
            radius=10,
            fill=accent_color
        )
        draw.text((400, badge_y + 25), status_text, font=label_font, fill=text_color, anchor="mm")
        
        # Draw main price
        price_text = f"${price_data['price']:.4f}"
        draw.text((400, 200), price_text, font=price_font, fill=text_color, anchor="mm")
        
        # Draw price change
        change_symbol = "+" if price_change >= 0 else ""
        change_text = f"{change_symbol}${price_change:.4f}"
        draw.text((400, 270), change_text, font=value_font, fill=text_color, anchor="mm")
        
        # Draw divider line
        draw.line([(50, 320), (750, 320)], fill=text_color, width=2)
        
        # Draw stats in two columns
        # Left column
        y_offset = 350
        
        # 1H Change
        draw.text((150, y_offset), "1H Change:", font=label_font, fill=text_color, anchor="mm")
        change_1h_text = f"{'+' if price_data['change_1h'] >= 0 else ''}{price_data['change_1h']:.2f}%"
        draw.text((150, y_offset + 35), change_1h_text, font=value_font, fill=text_color, anchor="mm")
        
        # Right column - 24H Change
        draw.text((650, y_offset), "24H Change:", font=label_font, fill=text_color, anchor="mm")
        change_24h_text = f"{'+' if price_data['change_24h'] >= 0 else ''}{price_data['change_24h']:.2f}%"
        draw.text((650, y_offset + 35), change_24h_text, font=value_font, fill=text_color, anchor="mm")
        
        # Bottom info
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')
        draw.text((400, 470), timestamp, font=small_font, fill=text_color, anchor="mm")
        
        return img
    
    def send_price_alert(self, price_data, price_change):
        """Send price alert with image and caption"""
        try:
            # Create the image
            img = self.create_price_image(price_data, price_change)
            
            # Convert to bytes
            bio = io.BytesIO()
            img.save(bio, 'PNG')
            bio.seek(0)
            
            # Create caption
            direction_emoji = "🟢" if price_change >= 0 else "🔴"
            change_symbol = "+" if price_change >= 0 else ""
            
            caption = f"""{direction_emoji} **HBAR Price Update**

💰 **${price_data['price']:.4f}** USD
{change_symbol}${price_change:.4f} from last alert

📊 **Volume (24h):** ${price_data['volume_24h']/1e6:.1f}M
💎 **Market Cap:** ${price_data['market_cap']/1e9:.2f}B

_Educational information only, not financial advice._
"""
            
            # Send photo with caption
            self.bot.send_photo(
                chat_id=self.channel_id,
                photo=bio,
                caption=caption,
                parse_mode='Markdown'
            )
            
            print(f"✅ Image sent at {datetime.now()}")
            return True
            
        except Exception as e:
            print(f"❌ Error sending image: {e}")
            return False
    
    def check_and_post_price(self):
        """Check price and post if changed by $0.01 or more"""
        price_data = self.get_hbar_price()
        
        if not price_data:
            return
        
        current_price = price_data['price']
        
        # Post on first run
        if self.last_posted_price is None:
            print(f"📍 Initial price: ${current_price:.4f}")
            self.send_price_alert(price_data, 0)
            self.last_posted_price = current_price
            return
        
        # Calculate price change
        price_change = current_price - self.last_posted_price
        
        # Check if change exceeds threshold
        if abs(price_change) >= self.price_threshold:
            print(f"🚨 Price moved ${abs(price_change):.4f}! Creating image and posting...")
            
            if self.send_price_alert(price_data, price_change):
                self.last_posted_price = current_price
        else:
            print(f"⏳ Price: ${current_price:.4f} (change: ${price_change:.4f}, threshold: ${self.price_threshold})")
    
    def run_continuous(self):
        """Run the bot continuously, checking every 30 seconds"""
        print("=" * 60)
        print("🤖 HBAR PRICE ALERT BOT WITH IMAGES")
        print("=" * 60)
        print(f"📱 Channel: {self.channel_id}")
        print(f"💵 Alert Threshold: ${self.price_threshold} change")
        print(f"⏱️  Check Interval: Every 30 seconds")
        print(f"🎨 Image Generation: Enabled")
        print("=" * 60)
        
        while True:
            try:
                self.check_and_post_price()
                time.sleep(30)  # Check every 30 seconds
            except KeyboardInterrupt:
                print("\n👋 Bot stopped by user")
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                time.sleep(30)

def main():
    # Get credentials from environment variables
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    CHANNEL_ID = os.getenv('TELEGRAM_CHANNEL_ID')
    
    if not BOT_TOKEN or not CHANNEL_ID:
        print("❌ Error: Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID environment variables")
        return
    
    print(f"✅ Bot Token: {BOT_TOKEN[:10]}...{BOT_TOKEN[-10:]}")
    print(f"✅ Channel: {CHANNEL_ID}")
    print()
    
    bot = HBARPriceBot(BOT_TOKEN, CHANNEL_ID)
    bot.run_continuous()

if __name__ == "__main__":
    main()
