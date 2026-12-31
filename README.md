# Earth for My Dual Universe

Earth at 1:51 scale for [MyDU](https://www.dualuniverse.game/) servers: real terrain, coastlines and climates, on a planet the size of Alioth, with 15 markets in the capitals of the world.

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

It then finds a free id and a free position, asks for your confirmation, installs the planet and the markets, and restarts the server. After the restart, it asks for your password once more to finish. Allow about 10 minutes.

If something stops halfway, fix the problem and run the same command again: it continues where it left off.

> The last step recreates the bot orders of **all** the markets of your server, like the Seed button of the backoffice. Player orders are not affected.

### From another computer

If you cannot open a terminal on the server, `install.py` can run on any computer that opens the backoffice. This needs Python 3.6 or newer:

```sh
python3 install.py --url https://my-server:12000
```

It then asks you to copy `market_orders.csv` to the server and to restart it yourself.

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

This is the **center** of the planet, in space. The script refuses a position less than 1300 km from the center of another planet or moon. It does not check stations and ships: make sure the area is empty.

## Options

Add them at the end of the command.

| Option | Use |
| --- | --- |
| `--position POS` | Center of the planet |
| `--id ID` | Construct id of the planet, the first free one from 131 by default |
| `--name NAME` | Name of the planet, `Earth` by default |
| `--no-markets` | Planet only, without markets, territories and bot orders |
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
| A player ends up in space | They were connected during the import. Teleport them from the backoffice |

## Uninstall

This is permanent, and removes everything that was dug on the planet. Move players and constructs away first, and make a backup.

1. In the backoffice, open Territories, search for `Market` and delete the 32 tiles that belong to Earth. Tiles of the other planets are in the same list: check the planet each time.
2. In Constructs, delete the 15 Earth markets, then the planet (Hard Delete). Check the name and the parent id before each deletion.
3. In Item Hierarchy, delete the `Earth` item.
4. Delete `data/market_orders/<planet id>.csv`.
5. Restart the whole server.

## License and credits

Released under the [MIT license](LICENSE).

Dual Universe and MyDU are the property of Novaquark. This is a community project, not affiliated with Novaquark.
