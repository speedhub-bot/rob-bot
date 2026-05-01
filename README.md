# Rob Bot

A powerful Telegram bot for Roblox cookie management, built with [Pyrogram](https://pyrogram.org/). Features comprehensive cookie checking with 40+ data points, game-specific verification for 30+ games, and a full suite of cookie management tools.

## Features

### Cookie Checking
- Full account statistics analysis (40+ data fields)
- Robux balance, Billing, Pending, RAP calculation
- Premium, Email, 2FA, PIN, Phone verification
- Rare items detection (Headless, Korblox, Dominus, etc.)
- Badges and Gamepasses listing
- Group ownership and funds
- Friends, Followers, Followings count
- Country registration, Age group, Verified age/voice
- Sessions, Inventory/Trade privacy, Bundles
- Weekly playtime, Favorite places
- Registration date, Display name

### Game-Specific Checks
- Support for 30+ popular Roblox games
- Game badges and gamepasses verification
- Supported games include: Adopt Me, Blox Fruits, BedWars, Pet Simulator 99, Jailbreak, Murder Mystery 2, Bee Swarm Simulator, Anime Adventures, Tower Defense Simulator, Royal High, Blade Ball, and many more

### Cookie Management Tools
- **Cookie Validator** - Quick validity checks for bulk cookies
- **Cookie Refresher** - Mass cookie refresh using auth ticket method
- **Cookie Sorter** - Merge multiple files and remove duplicates
- **Cookie Splitter** - Split cookies into smaller files (100 per file)

### Proxy Tools
- Proxy checker with concurrent testing
- Multiple format support (http, https, socks4, socks5)
- Auto-rotation during cookie checks
- Upload/manage proxy lists

### Transaction Analysis
- Yearly transaction summary
- All-time donation tracking
- Pending Robux analysis

### Advanced Features
- Configurable check parameters (toggle individual data fields)
- Multiple output formats (TXT/ZIP)
- Queue system with VIP priority
- VIP system (Telegram Stars / CryptoBot USDT)
- Referral system with bonus checks (3 checks per referral)
- Admin panel with full moderation tools
- Discord webhook notifications
- Rate limiting (5 free checks/day)
- Concurrent checking (50 threads)

## Quick Start

### Prerequisites
- Python 3.10+
- Linux server (Ubuntu/Debian recommended)

### Installation (Linux Server)

```bash
# Clone the repository
git clone https://github.com/speedhub-bot/rob-bot.git
cd rob-bot

# Quick deploy (installs Python, venv, dependencies)
bash deploy.sh

# Or manual install
pip install -r requirements.txt

# Run the bot
source venv/bin/activate
python main.py
```

### Run as systemd service (recommended for servers)

```bash
# Copy service file and enable
sudo cp robbot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now robbot

# Check status / logs
sudo systemctl status robbot
sudo journalctl -u robbot -f
```

### Configuration

Credentials are pre-configured with defaults in `config.py`. Override via `.env` if needed:

```env
API_ID=31206680
API_HASH=39d0b0430309434e7ab02ab1742dd170
BOT_TOKEN=8246274336:AAE6h0oMGhOWcw_ARxURVu9gHqRSg7snIEE
ADMINS=5944410248

# Optional
CRYPTOBOT_API_KEY=your_cryptobot_key
DISCORD_WEBHOOK_URL=your_webhook_url
```

## Project Structure

```
rob-bot/
├── main.py                          # Entry point
├── requirements.txt                 # Dependencies
├── .env.example                     # Environment template
├── .gitignore
├── README.md
├── rob_bot/
│   ├── __init__.py
│   ├── config.py                    # Configuration & constants
│   ├── database.py                  # JSON-based user database
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── start.py                 # /start, main menu, help
│   │   ├── cookie_check.py          # Full cookie checking
│   │   ├── game_check.py            # Game-specific checks
│   │   ├── tools.py                 # Validator, refresher, sorter, splitter, proxy, transactions
│   │   ├── profile.py               # Profile, settings, VIP, referral
│   │   └── admin.py                 # Admin commands
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── roblox_api.py            # All Roblox API endpoints
│   │   ├── proxy_manager.py         # Proxy loading, rotation, checking
│   │   ├── cookie_tools.py          # Bulk operations & result formatting
│   │   └── helpers.py               # Formatting, Discord webhook
│   └── plugins/
│       ├── __init__.py
│       ├── queue.py                 # Priority queue system
│       └── vip.py                   # VIP & CryptoBot payments
└── data/                            # Runtime data (gitignored)
    ├── users/                       # User JSON databases
    ├── cookies/                     # Temp cookie storage
    ├── results/                     # Check results output
    ├── logs/                        # Bot logs
    └── proxies.txt                  # Proxy list
```

## Commands

### User Commands
| Command | Description |
|---------|-------------|
| `/start` | Start the bot & main menu |
| `/menu` | Show main menu |
| `/ref` | Get referral link |
| `/profile` | View your profile & stats |

### Admin Commands
| Command | Description |
|---------|-------------|
| `/ban <user_id> [reason]` | Ban a user |
| `/unban <user_id>` | Unban a user |
| `/banlist` | List all banned users |
| `/setvip <user_id> [days]` | Give VIP to a user |
| `/stats` | Bot statistics |
| `/broadcast <message>` | Send message to all users |
| `/post` | Forward replied message to all users |
| `/setproxy` | Set proxy list |
| `/listproxy` | Show loaded proxies |
| `/restart` | Clear all queues |
| `/soob <user_id> <msg>` | Send DM to a user |

## Roblox API Coverage

The bot uses 30+ Roblox API endpoints for comprehensive data:
- Account info, authentication, user details
- Economy (Robux, billing, transactions, RAP)
- Inventory (collectibles, gamepasses, badges, bundles)
- Social (friends, followers, groups)
- Privacy settings, sessions, phone, age verification
- Game universe data, game badges, game passes
- Cookie refresh via auth ticket method

## License

For educational purposes only. Users are responsible for compliance with Roblox's Terms of Service.
