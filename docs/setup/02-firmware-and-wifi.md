# 02. Flash a board and give it WiFi

Every board runs the same program, `apps/encoder-node`.

## Flash

```bash
mise run setup:arduino            # once per computer
mise run fw:flash                 # compiles and uploads apps/encoder-node to the board on $PORT
PORT=/dev/cu.usbserial-XXXX mise run fw:flash     # if your port is different (ls /dev/cu.usbserial*)
```

If the upload says the port is busy, close any browser tab connected to the board (the serial and WiFi setup
apps hold the port). If the board isn't found at all, plug it in directly rather than through a hub, and try
another USB cable: some are charge-only.

A normal upload keeps the board's saved WiFi.

## WiFi

The ESP8266 joins **2.4 GHz networks with a plain password (WPA2-Personal)** only. A home router or a phone
hotspot works. A 5 GHz-only network, a WPA3-only network or a campus login network (eduroam) doesn't.

1. Start the receiver (`mise run receiver`) and open http://127.0.0.1:8766/setup in Chrome, Edge or Arc
   (Web Serial).
2. Click **Connect to board** and pick the USB serial port. The page lists the networks the board can hear.
3. Click your network, type the password, and click **Save and connect**.
4. Within about 10 seconds it shows the board's IP. If not, it says why: network not found, wrong password, or
   network type not supported.
5. Close the tab, so the port is free for the next flash.

The board remembers the network after power-off. The password is kept in the board's flash, unencrypted, like
any ESP8266 WiFi setting.

Without the page, type these at 115200 baud (`mise run fw:monitor`): `ssid <name>`, `pass <password>`,
`status`, `scan`, `forget`.

## Signal

The receiver shows each board's signal and lost packets. At −75 dBm or weaker, a lot of packets are lost and
the arm moves in jumps on screen: move the board or the router closer.
