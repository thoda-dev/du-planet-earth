# Earth for My Dual Universe

Earth at 1:51 scale for [MyDU](https://www.dualuniverse.game/) servers: real terrain, coastlines and climates, on a planet the size of Alioth, with 15 markets in the capitals of the world. The Moon comes with it, if you want it.

One script installs everything. Players have nothing to download: the planet only uses soils, trees and rocks that are already in the game.

| Americas | Europe and Africa | Asia and Oceania |
| --- | --- | --- |
| ![Americas](images/americas.jpg) | ![Europe and Africa](images/europe-africa.jpg) | ![Asia and Oceania](images/asia-oceania.jpg) |

## What you get

- **The planet**: 126 km radius, 1 g, breathable atmosphere, oceans, all ore tiers.
- **15 markets**: Paris, London, Cairo, Nairobi, Pretoria, Moscow, New Delhi, Beijing, Tokyo, Jakarta, Canberra, Washington, Mexico City, Brasilia and Buenos Aires. Trees are cleared in a 500 m wide circle around each one. Some markets are up to 2.3 km away from the exact city, on flatter ground.
- **Protected territories**: the 32 tiles under the markets belong to Aphelia, so nobody can claim them.
- **Bot orders** on every market.
- **An entry on the system map.**
- **The Moon** (optional): 34 km radius, real craters and maria from NASA data, the same ore logic as Earth, and a market at Tranquility Base, where Apollo 11 landed. See [The Moon](#the-moon).

## Requirements

- A MyDU server that you administer, on Linux or Windows, with a backoffice administrator account. Made with MyDU 1.5.17.
- The stock Alioth markets still on the server: the script copies "Market Alioth 16" to build the Earth markets.

Nothing to install: the script runs in the `sandbox` container that comes with MyDU, like MyDU's own administration scripts.

## Install

1. **Back up your server**: `scripts/backup.sh` on Linux, `scripts\backup.bat` on Windows, from the MyDU folder.
2. Download this repository on the machine that hosts MyDU.
3. Ask your players to disconnect.
4. With the server running, open a terminal in the folder of this repository and start the script with the path of your MyDU folder, the one that contains `docker-compose.yml`:

   ```sh
   # Linux
   sh install.sh /path/to/mydu
   ```

   ```bat
   :: Windows
   install.bat "C:\path\to\mydu"
   ```

The script asks for your backoffice user name and password. They are only sent to your backoffice and are never saved.

It asks if you want the Moon too, finds free ids and a free position, asks for your confirmation, installs everything, and restarts the server. After the restart, it asks for your password once more to finish. Allow about 10 minutes.

If something stops halfway, fix the problem and run the same command again: it continues where it left off.

> The last step recreates the bot orders of **all** the markets of your server, like the Seed button of the backoffice. Player orders are not affected.

### From another computer

If you cannot open a terminal on the server, `install.py` can run on any computer that opens the backoffice. This needs Python 3.6 or newer:

```sh
python3 install.py --url https://my-server:12000
```

It then asks you to copy `market_orders.csv` to the server and to restart it yourself.

## The Moon

| The Moon | Seen from Canberra |
| --- | --- |
| ![The Moon](images/moon.jpg) | ![The Moon seen from Canberra](images/moon-from-earth.jpg) |

The installer asks if you want it. To add it later to an Earth that is already installed, use the separate script, with the same preparation as above (backup, players disconnected, server running):

```sh
# Linux
sh add-moon.sh /path/to/mydu
```

```bat
:: Windows
add-moon.bat "C:\path\to\mydu"
```

It asks for the construct id of your Earth, shown in the Constructs page of the backoffice.

### Market Tranquility Base

The Moon has one market, and its place is a tribute to Apollo 11. On July 20, 1969, Neil Armstrong and Buzz Aldrin landed the Eagle in the Sea of Tranquility and became the first humans to walk on the Moon. They named their landing site Tranquility Base, and the market carries that name.

The exact landing site (0.674° N, 23.473° E) is about 430 m from the market, on foot. Nothing marks it: it is up to you to build something there.

### Why it is closer than the real one

The size of the Moon is at 1:51, like Earth, but its distance is not. At 1:51 it would be 7,600 km away. We tried it: from the ground, the game did not show it at all, and it was hard to find on the system map.

It is therefore **1,800 km** from the center of Earth, about 4 times closer than at scale. It looks about 4 times wider in the sky than the real one, close to the size of Alioth Moon 1 seen from Alioth, and the trip is shorter.

The Moon does not move, so only one half of Earth can see it: the side of the Pacific. It is high in the sky in Canberra, and always below the horizon in Paris. Its near side faces Earth, like the real one.

If something is already there, `add-moon` puts the Moon on another side of Earth, at the same distance.

## Choose the position

By default the center of Earth is at `-36000000 30000000 -42000000`. If the place is taken, the script proposes the closest free one. In both cases you can type another position instead, in meters or in the in-game format:

```
-50000000 10000000 20000000
::pos{0,0,-50000000,10000000,20000000}
```

You can also give it on the command line:

```sh
sh install.sh /path/to/mydu --position "::pos{0,0,-50000000,10000000,20000000}"
```

This is the **center** of the planet, in space. The script refuses a position less than 1300 km from the center of another planet or moon. With the Moon, the place of the Moon must be free too. It does not check stations and ships: make sure the area is empty.

## Options

Add them at the end of the command.

| Option | Use |
| --- | --- |
| `--position POS` | Center of the planet |
| `--id ID` | Construct id of the planet (of the Moon with `add-moon`), the first free one from 131 by default |
| `--name NAME` | Name of the planet, `Earth` by default |
| `--moon`, `--no-moon` | Install the Moon or not, without asking |
| `--moon-name NAME` | Name of the Moon, `Moon` by default |
| `--earth ID` | `add-moon` only: construct id of your Earth, without asking |
| `--no-markets` | No markets, territories and bot orders |
| `--template ID` | Id of the market to copy, if "Market Alioth 16" is not construct 150026 on your server |
| `--user NAME` | Backoffice user name |
| `--url URL` | `install.py` only: backoffice address, `https://localhost:12000` by default |
| `--insecure` | `install.py` only: accept a self-signed certificate on a public address |

## Visit

In the backoffice, open Players, pick a player, then Teleportation and Custom position. Use the id of the planet as construct id, with one of these positions:

| Place | X | Y | Z | What to see |
| --- | --- | --- | --- | --- |
| Landes, France | 221770.1 | 129694.7 | 218576.5 | Flat forest and undergrowth |
| Louisiana | 128297.1 | 22198.4 | 194458.5 | Swamps with real ponds |
| Rocky Mountains | 102695.1 | 35505.9 | 211176.3 | Snow and ridges |
| Amazonia | 187559.2 | 18759.6 | 121839.9 | Dense jungle |

These positions are relative to the planet: they stay valid wherever you put it.

## Ores

Veins to dig in the ground, like on Alioth during the alpha. No mod is needed.

| Tier | Depth | Where |
| --- | --- | --- |
| T1 | 100 to 450 m | The four ores, everywhere |
| T2 | 500 to 1,000 m | Two main ores per area, a third one in smaller quantity |
| T3 | 2,000 to 2,500 m | About one tile in two |
| T4 | 3,500 to 4,000 m | About one tile in five |
| T5 | 5,000 to 5,500 m | About one tile in ten |

A few rare mega veins hold several million liters. Small rocks can be picked up on the surface: mostly T1, some T2, very little T3.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| Error 413 | The web server refuses the file. In `nginx/conf.d`, set `client_max_body_size 100M;` for the backoffice port, then restart nginx |
| Docker does not answer, or "permission denied" | Check that Docker is running. On Linux, run the script with `sudo` |
| "Address already in use" when the script starts | The `sandbox` container is already running. Run `docker compose stop sandbox` in the MyDU folder, then start again |
| The planet does not show up in game | Restart the whole server, not a single service |
| The markets are empty | Check that `data/market_orders/<planet id>.csv` exists, then use Seed on the Markets page of the backoffice |
| The Moon is not in the sky | It is only visible from the side of the Pacific. Try from Canberra, looking northeast |
| A player ends up in space | They were connected during the import. Teleport them from the backoffice |

## Uninstall

This is permanent, and removes everything that was dug on the planet. Move players and constructs away first, and make a backup.

1. In the backoffice, open Territories, search for `Market` and delete the 32 tiles that belong to Earth, and the one that belongs to the Moon. Tiles of the other planets are in the same list: check the planet each time.
2. In Constructs, delete the 15 Earth markets and the Moon market, then the Moon and the planet (Hard Delete). Check the name and the parent id before each deletion.
3. In Item Hierarchy, delete the `Earth` item.
4. Delete `data/market_orders/<planet id>.csv`, for Earth and for the Moon.
5. Restart the whole server.

To remove only the Moon: delete its tile, its market, then the Moon itself and its csv file. In Item Hierarchy, open the `Earth` item and take the id of the Moon out of `moonsConstructId`. Then restart the whole server.

## License and credits

Released under the [MIT license](LICENSE).

The relief and the colors of the Moon come from the [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720) of NASA's Scientific Visualization Studio, made from the LOLA and LROC instruments of the Lunar Reconnaissance Orbiter.

Dual Universe and MyDU are the property of Novaquark. This is a community project, not affiliated with Novaquark.
