# WhatsApp MCP Server

This is a Model Context Protocol (MCP) server for WhatsApp.

With this you can search and read your personal Whatsapp messages (including images, videos, documents, and audio messages), search your contacts and send messages to either individuals or groups. You can also send media files including images, videos, documents, and audio messages.

It connects to your **personal WhatsApp account** directly via the Whatsapp web multidevice API (using the [whatsmeow](https://github.com/tulir/whatsmeow) library). All your messages are stored locally in a SQLite database and only sent to an LLM (such as Claude) when the agent accesses them through tools (which you control).

Here's an example of what you can do when it's connected to Claude.

![WhatsApp MCP](./example-use.png)

> To get updates on this and other projects I work on [enter your email here](https://docs.google.com/forms/d/1rTF9wMBTN0vPfzWuQa2BjfGKdKIpTbyeKxhPMcEzgyI/preview)

> *Caution:* as with many MCP servers, the WhatsApp MCP is subject to [the lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/). This means that project injection could lead to private data exfiltration.

## Installation

### Prerequisites

- Go
- Python 3.6+
- Anthropic Claude Desktop app (or Cursor)
- UV (Python package manager), install with `curl -LsSf https://astral.sh/uv/install.sh | sh`
- FFmpeg (_optional_) - Only needed for audio messages. If you want to send audio files as playable WhatsApp voice messages, they must be in `.ogg` Opus format. With FFmpeg installed, the MCP server will automatically convert non-Opus audio files. Without FFmpeg, you can still send raw audio files using the `send_file` tool.

### Steps

1. **Clone this repository**

   ```bash
   git clone https://github.com/lharries/whatsapp-mcp.git
   cd whatsapp-mcp
   ```

2. **Run the WhatsApp bridge**

   Navigate to the whatsapp-bridge directory and run the Go application:

   ```bash
   cd whatsapp-bridge
   go run main.go
   ```

   The first time you run it, you will be prompted to scan a QR code. Scan the QR code with your WhatsApp mobile app to authenticate.

   After approximately 20 days, you will might need to re-authenticate.

3. **Connect to the MCP server**

   Copy the below json with the appropriate {{PATH}} values:

   ```json
   {
     "mcpServers": {
       "whatsapp": {
         "command": "{{PATH_TO_UV}}", // Run `which uv` and place the output here
         "args": [
           "--directory",
           "{{PATH_TO_SRC}}/whatsapp-mcp/whatsapp-mcp-server", // cd into the repo, run `pwd` and enter the output here + "/whatsapp-mcp-server"
           "run",
           "main.py"
         ]
       }
     }
   }
   ```

   For **Claude**, save this as `claude_desktop_config.json` in your Claude Desktop configuration directory at:

   ```
   ~/Library/Application Support/Claude/claude_desktop_config.json
   ```

   For **Cursor**, save this as `mcp.json` in your Cursor configuration directory at:

   ```
   ~/.cursor/mcp.json
   ```

4. **Restart Claude Desktop / Cursor**

   Open Claude Desktop and you should now see WhatsApp as an available integration.

   Or restart Cursor.

### Windows Codex with an existing Mac installation

If the WhatsApp bridge and Python environment already run on a Mac, Windows
Codex can launch the Python MCP server on the Mac over SSH and carry MCP over
standard input and output. The bridge, WhatsApp session, and SQLite database
stay on the Mac. The bridge is started separately and its HTTP port does not
need to be reachable from Windows.

1. Choose a stable hostname that resolves from Windows, such as
   `your-mac.local`. Use the hostname as the SSH destination so Windows can
   resolve the current address when opening a new connection.
2. Set up SSH key authentication on the private network. Verify the Mac's
   SSH host key through a trusted channel and save it in Windows
   `known_hosts`. Test the connection with `ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes mac-user@your-mac.local "printf SSH_OK"`.
   The command should produce only `SSH_OK` on stdout. If the same verified
   Mac key is already stored under a previous address, you can also use
   `-o HostKeyAlias=<previous-known-hosts-name>` in the test and Codex
   arguments. This alias is used for host key lookup, while SSH still
   connects to the hostname.
3. Add the following to `%USERPROFILE%\.codex\config.toml`, replacing the Mac
   username, hostname, and absolute paths. The example uses an existing
   Python virtual environment on the Mac.

   ```toml
   [mcp_servers.whatsapp]
   command = 'C:\Windows\System32\OpenSSH\ssh.exe'
   args = [
     "-T",
     "-o", "BatchMode=yes",
     "-o", "StrictHostKeyChecking=yes",
     "-o", "ConnectTimeout=8",
     "mac-user@your-mac.local",
     "cd '/absolute/path/to/whatsapp-mcp/whatsapp-mcp-server' && exec '/absolute/path/to/whatsapp-mcp/whatsapp-mcp-server/.venv/bin/python' -B main.py",
   ]
   ```

4. Reload MCP connections or restart Codex. Try
   `list_chats(limit=1, include_last_message=true)` as a read check.
   Using `include_last_message=true` avoids a SQL join issue in versions
   affected by the `false` case. A successful read verifies the MCP
   connection and local database access. Live WhatsApp operations also
   require the Mac bridge to be connected.

Paths returned for downloaded media refer to the Mac filesystem.

### Windows Compatibility

If you're running this project on Windows, be aware that `go-sqlite3` requires **CGO to be enabled** in order to compile and work properly. By default, **CGO is disabled on Windows**, so you need to explicitly enable it and have a C compiler installed.

#### Steps to get it working:

1. **Install a C compiler**  
   We recommend using [MSYS2](https://www.msys2.org/) to install a C compiler for Windows. After installing MSYS2, make sure to add the `ucrt64\bin` folder to your `PATH`.  
   → A step-by-step guide is available [here](https://code.visualstudio.com/docs/cpp/config-mingw).

2. **Enable CGO and run the app**

   ```bash
   cd whatsapp-bridge
   go env -w CGO_ENABLED=1
   go run main.go
   ```

Without this setup, you'll likely run into errors like:

> `Binary was compiled with 'CGO_ENABLED=0', go-sqlite3 requires cgo to work.`

## Architecture Overview

This application consists of two main components:

1. **Go WhatsApp Bridge** (`whatsapp-bridge/`): A Go application that connects to WhatsApp's web API, handles authentication via QR code, and stores message history in SQLite. It serves as the bridge between WhatsApp and the MCP server.

2. **Python MCP Server** (`whatsapp-mcp-server/`): A Python server implementing the Model Context Protocol (MCP), which provides standardized tools for Claude to interact with WhatsApp data and send/receive messages.

### Data Storage

- All message history is stored in a SQLite database within the `whatsapp-bridge/store/` directory
- The database maintains tables for chats and messages
- Messages are indexed for efficient searching and retrieval

## Usage

Once connected, you can interact with your WhatsApp contacts through Claude, leveraging Claude's AI capabilities in your WhatsApp conversations.

### MCP Tools

Claude can access the following tools to interact with WhatsApp:

- **search_contacts**: Search for contacts by name or phone number
- **list_messages**: Retrieve messages with optional filters and context
- **list_chats**: List available chats with metadata
- **get_chat**: Get information about a specific chat
- **get_direct_chat_by_contact**: Find a direct chat with a specific contact
- **get_contact_chats**: List all chats involving a specific contact
- **get_last_interaction**: Get the most recent message with a contact
- **get_message_context**: Retrieve context around a specific message
- **send_message**: Send a WhatsApp message to a specified phone number or group JID
- **send_file**: Send a file (image, video, raw audio, document) to a specified recipient
- **send_audio_message**: Send an audio file as a WhatsApp voice message (requires the file to be an .ogg opus file or ffmpeg must be installed)
- **download_media**: Download media from a WhatsApp message and get the local file path

### Real user mentions in text messages

The local bridge includes the focused change from
[upstream PR #321](https://github.com/lharries/whatsapp-mcp/pull/321), commit
`cb7ac64480ed2836899ac73613ba93cb4f670ac7`, plus Python MCP forwarding and offline tests.
No unrelated edit/delete features or dependency upgrades are required.

`send_message` accepts the optional `mentions` list. For each mentioned person,
include `@<user ID>` in the text and their verified phone number (country code,
digits only) or full personal JID in the list. Full `@lid` JIDs are preserved;
do not infer whether an ID is a phone number or LID from its length.

```python
send_message(
    recipient="GROUP_JID",
    message="Hello @15550000001 and @100000000000001",
    mentions=["15550000001", "100000000000001@lid"],
)
```

The example uses synthetic IDs and must not be sent as a test. The bridge sets
`ExtendedTextMessage.ContextInfo.MentionedJID` so the mentions are real tags.
Without `mentions` (or with `None`/`[]`), existing plain-text behavior is unchanged;
an `@` in the text alone does not tag anyone. This extension covers text messages,
not media captions or incoming mention extraction.

Run offline tests without starting the bridge or sending messages:

```sh
cd whatsapp-bridge
go test ./...
cd ../whatsapp-mcp-server
.venv/bin/python -B -m unittest -v test_mentions
```

After installing the change, restart the existing bridge in its owning terminal
and reconnect the Python MCP clients (including Windows Codex over SSH). An
already running Go binary or Python process does not reload changed source.
Use exactly one bridge; do not re-link or copy its WhatsApp session.

### Media Handling Features

The MCP server supports both sending and receiving various media types:

#### Media Sending

You can send various media types to your WhatsApp contacts:

- **Images, Videos, Documents**: Use the `send_file` tool to share any supported media type.
- **Voice Messages**: Use the `send_audio_message` tool to send audio files as playable WhatsApp voice messages.
  - For optimal compatibility, audio files should be in `.ogg` Opus format.
  - With FFmpeg installed, the system will automatically convert other audio formats (MP3, WAV, etc.) to the required format.
  - Without FFmpeg, you can still send raw audio files using the `send_file` tool, but they won't appear as playable voice messages.

#### Media Downloading

By default, just the metadata of the media is stored in the local database. The message will indicate that media was sent. To access this media you need to use the download_media tool which takes the `message_id` and `chat_jid` (which are shown when printing messages containing the meda), this downloads the media and then returns the file path which can be then opened or passed to another tool.

## Technical Details

1. Claude sends requests to the Python MCP server
2. The MCP server queries the Go bridge for WhatsApp data or directly to the SQLite database
3. The Go accesses the WhatsApp API and keeps the SQLite database up to date
4. Data flows back through the chain to Claude
5. When sending messages, the request flows from Claude through the MCP server to the Go bridge and to WhatsApp

## Troubleshooting

- If you encounter permission issues when running uv, you may need to add it to your PATH or use the full path to the executable.
- Make sure both the Go application and the Python server are running for the integration to work properly.

### Authentication Issues

- **QR Code Not Displaying**: If the QR code doesn't appear, try restarting the authentication script. If issues persist, check if your terminal supports displaying QR codes.
- **WhatsApp Already Logged In**: If your session is already active, the Go bridge will automatically reconnect without showing a QR code.
- **Device Limit Reached**: WhatsApp limits the number of linked devices. If you reach this limit, you'll need to remove an existing device from WhatsApp on your phone (Settings > Linked Devices).
- **No Messages Loading**: After initial authentication, it can take several minutes for your message history to load, especially if you have many chats.
- **WhatsApp Out of Sync**: If your WhatsApp messages get out of sync with the bridge, delete both database files (`whatsapp-bridge/store/messages.db` and `whatsapp-bridge/store/whatsapp.db`) and restart the bridge to re-authenticate.

For additional Claude Desktop integration troubleshooting, see the [MCP documentation](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues). The documentation includes helpful tips for checking logs and resolving common issues.
