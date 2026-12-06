# njsPC-HA
njsPC-HA is a custom integration for [Home Assistant](https://www.home-assistant.io/) to interact with [nodejs-PoolController](https://github.com/tagyoureit/nodejs-poolController).

# Requirement
Home Assistant 2026.11.0 or newer (declared in `hacs.json`; current hassfest does not accept a `homeassistant` key in `manifest.json`), with [nodejs-poolController](https://github.com/tagyoureit/nodejs-poolController) 10.x. The integration talks to the controller's local HTTP API and Socket.IO feed. Equipment is referred to by product name (IntelliCenter, EasyTouch, IntelliFlo, IntelliChlor, Aquarite). This repository does not ship manufacturer logos.

# Installation

## HACS (preferred)
Add the repository URL as a custom [repository integration](https://hacs.xyz/docs/faq/custom_repositories).

## Manual
Copy the njspc_ha folder from this repo to config/custom_components (create custom_components folder if it doesn't exist already)

## Setup
Once njsPC-HA is installed, you can set it up by adding it as an integration.  The integration should automatically find the instance of nodejs-poolcontroller for you.  If it doesn't, it'll prompt you to enter the IP address and port (default 4200).

> **Docker users:** If both Home Assistant and nodejs-poolController run in Docker on the same host, SSDP auto-discovery may find multiple instances — one for each Docker network the njsPC container is attached to. Keep the entry that uses the container's **direct IP on its own bridge network** (e.g. `172.26.0.x`) and delete any duplicates discovered via Docker's default bridge gateway (`172.17.0.1`). The default-bridge entry often produces incomplete device lists. You can find the correct container IP in Portainer under the njsPC stack's network details.
>
> When entering the host manually, a bare IP address (for example `192.168.1.100`) uses http on the port you enter (default 4200). If the controller is behind HTTPS, paste `https://` in the host field or turn on Use HTTPS.


# Data
njsPC-HA communicates with nodejs-PoolController via the native API, the same way dashPanel works.  This removes the need for MQTT.  If the data connection is lost, the entities in Home Assistant will go unavailable.  njsPC-HA will try to reconnect until the connection is established again.  Data for things like light shows and heater options are pulled directly from nodejs-PoolController so should stay up to date with any changes.

## Supported
- Temperatures
- Pumps
    - RPM
    - Watts
    - Flow
    - Status
    - Running state from rpm, watts, flow, or a relay. A protocol command byte is not treated as "on".
- Lights
    - light shows / colors show up as effects in Home Assistant
    - Dimmer circuits (njsPC type name `dimmer`) are brightness lights. Level 0-100 is mapped to Home Assistant brightness 0-255.
- Circuits
- Features
- Light Groups
- Circuit Groups
- Heaters
    - Cooling options are supported
    - If there are only 2 options (off/heat) then the climate modes will reflect that.  If there are more options like `solar preferred` or `heat pump only`, the climate mode will be `AUTO` and the different options will be presets.
- SWG
    - Setpoints per body
    - Current output
    - Super chlorinate
    - Super chlorinate duration (hrs)
    - Super chlorinate time remaining (seconds)
    - Salt level
        - Salt target and salt needed are attributes
    - Status
    - Salt Target
    - Salt Needed
- pH/Orp
- Schedules (toggle)
- Chem Controllers
- Filters

# EVENT BUS
If there is something in nodejs-PoolController that isn't in njsPC-HA, you can manipulate the data yourself.  All incoming data is sent to the Home Assistant event bus under the event `njspc-ha_event`.  You can subscribe and view these events in the `EVENTS` tab in `Developer Tools`.  The event topic is found in `data.evt` and the data is `data.data`.  These are the same messages that Dashpanel receives which you can view them by using the developer console on your browser.  If you find something you think should be added to this integration, just let us know.

# Version 0.5.0
This fork targets current Home Assistant and nodejs-poolController 10.x.

- Body heaters use the climate temperature properties introduced in Home Assistant 2026.11 (`native_temperature_unit`, `native_current_temperature`, `native_target_temperature`, and the high/low range). The previous property names stop working in Home Assistant 2027.11. The body stays a climate entity so heat modes such as solar preferred remain presets. On cores older than 2026.11 the same values are published under the previous property names, which is what the pytest harness (Home Assistant 2025.1, the newest core published for that plugin) can load.
- Config flow accepts HTTPS and no longer crashes discovery by passing a unique id into the entry-data matcher.
- Pump running state, scalar max speed, dimmer brightness, salt-cell sensors that were missing from the first snapshot, and super-chlorinate time remaining are covered by mocked njsPC responses.
- Device identifiers no longer include the panel model string, so a renamed model does not create a second device. Entity unique ids are unchanged, so existing entity history stays attached.

Screenshots below are Home Assistant dashboards.

# Home Assistant
![Home Assistant](/images/lovelace.png)
![SWG](/images/swg.png)
![Colorlogic Lights](/images/light.png)
![Heater](/images/heater.png)
