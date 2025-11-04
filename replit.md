# Overview

This is a Discord bot designed for managing treasury operations for the "Redfox" community. The bot integrates with Google Sheets to track financial transactions (purchases, sales, donations) and manages daily presence tracking for community members. It includes a Flask-based keep-alive server to maintain uptime on Replit's hosting platform.

## Recent Changes (November 2025)
- Fixed code organization: removed duplicate imports and consolidated Flask keep-alive code directly in bot.py
- Corrected async/await handling for cog loading (présence.py now loads without RuntimeWarning)
- Fixed syntax errors in vente and don commands (update_vente_joueur_sheet calls)
- Cleaned up project: removed unused files (main.py, keep_alive.py)
- Flask server now runs exclusively on port 5000 for public access

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Bot Framework
- **Discord.py**: The bot uses discord.py as the core framework for Discord interactions
- **Command Extensions**: Implements discord.ext.commands for structured command handling
- **Cogs System**: Modular architecture using cogs (presence.py) for separating concerns and features

## Keep-Alive Mechanism
- **Flask Web Server**: Runs a simple Flask server on port 5000 for public access and health checks
- **Threading**: Uses Python threading to run Flask server in background while Discord bot operates in main thread
- **Purpose**: Prevents Replit from shutting down the bot due to inactivity
- **Integration**: Flask code is embedded directly in bot.py (lines 1-29) and starts automatically on import

## Data Persistence
- **Google Sheets API**: Uses gspread library for spreadsheet operations
- **OAuth2 Authentication**: Service account authentication via credentials.json for secure API access
- **In-Memory Storage**: Presence data stored in memory (resets daily) using Python sets for each category
- **Spreadsheet Schema**: "Trésorerie Redfox" sheet tracks financial transactions with a base reserve of 200,000

## Presence Management System
- **Daily Reset**: Presence tracking resets daily at configured hour (12:00 FR time)
- **Interactive UI**: Discord buttons for users to self-report presence status
- **Four Categories**: Before 21h, Evening (21h+), Late (23h+), and Absent
- **Real-time Updates**: Embed message updates dynamically as users click buttons
- **Timezone Handling**: Uses pytz for French timezone (Europe/Paris) calculations

## Discord Integration
- **Channel-based Operations**: 
  - Treasury display channel (ID: 1434502355323326544)
  - Transaction log channel (ID: 1434520957585985709)
  - Presence channel (by name: "présences")
- **Intents**: Uses message_content intent for command processing
- **Embeds**: Rich embed messages for presence tracking with color coding and formatting

## Configuration Management
- **Environment Variables**: Discord token stored as environment variable (discord_token)
- **Constants**: Treasury base amount, channel IDs, and presence times defined as constants
- **Credentials**: Google service account credentials stored in credentials.json file

# External Dependencies

## Third-party Services
- **Discord API**: Core platform for bot operations and user interactions
- **Google Sheets API**: Backend data storage for treasury transactions
- **Google Cloud Platform**: Service account authentication and API access

## Python Libraries
- **discord.py**: Discord bot framework and API wrapper
- **flask**: Lightweight web framework for keep-alive server
- **gspread**: Google Sheets API client library
- **oauth2client**: OAuth2 authentication for Google services
- **pytz**: Timezone handling for French timezone operations

## Hosting Platform
- **Replit**: Cloud-based development and hosting environment
- **Requirement**: Keep-alive mechanism needed to prevent automatic shutdown
- **Port**: Uses port 5000 exclusively for Flask server (public webview access)
- **Free Plan Limitation**: Bot will sleep after 15 minutes of inactivity and restart on next visit