#!/usr/bin/env python3
"""Install the planet Earth, its 15 markets and their protected territories on a MyDU server.

Requires Python 3.8+, nothing else. Works through the MyDU backoffice, so it can run on the server
or on any computer that can open the backoffice.

  python install.py --server "/path/to/mydu"                 on the machine that hosts MyDU (recommended)
  python install.py --url https://my-server:12000            from another computer

If it stops halfway, run the same command again: it continues where it left off.
Back up your server first."""
import argparse, copy, getpass, gzip, http.cookiejar, ipaddress, json, math, os, re, shutil, ssl, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request, uuid
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST_ID, LAST_ID = 131, 399      # construct ids usable for a planet: the stock asteroids start at 400
MIN_DISTANCE = 1_300_000          # meters between the centers of two planets
STEP = 1_000_000                  # meters between two positions tried when the default one is taken
APHELIA = 2                       # player id of the special owner of the stock markets
TERRITORY_UNIT = 1358842892       # item type used by the stock market territories
CORE_SERVICES = "kafka postgres mongo rabbitmq redis zookeeper smtp".split()
GAME_SERVICES = "front node voxel market orleans constructs backoffice queueing".split()


class InstallError(Exception):
    pass


def fail(message):
    raise InstallError(message)


# --- HTML forms -------------------------------------------------------------------------------------

class Page(HTMLParser):
    """The little we need from a backoffice page: its title, its forms and its messages."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.title, self.forms, self.messages, self._form, self._area, self._in_title = "", [], [], None, None, False
        self._message_depth = 0
        self.html = html
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "title" and not self.title:
            self._in_title = True
        elif tag == "form":
            self._form = {"action": a.get("action", ""), "fields": {}, "checkboxes": [], "buttons": [], "options": {}}
            self.forms.append(self._form)
        elif tag == "button" and self._form is not None:
            self._form["buttons"].append(a.get("formaction", ""))
        elif self._form is not None and a.get("name"):
            if tag == "input":
                kind = a.get("type", "text").lower()
                if kind in ("checkbox", "radio"):
                    self._form["checkboxes"].append(a["name"])
                    if "checked" in a:
                        self._form["fields"][a["name"]] = a.get("value") or "on"
                elif kind not in ("file", "submit", "button"):
                    self._form["fields"].setdefault(a["name"], a.get("value", ""))
            elif tag == "textarea":
                self._area = a["name"]
                self._form["fields"][self._area] = ""
            elif tag == "select":
                self._select = a["name"]
                self._form["options"][self._select] = []
        if tag == "option" and self._form is not None and getattr(self, "_select", None) in self._form["options"]:
            self._form["options"][self._select].append(a.get("value", ""))
        if tag == "div":
            if self._message_depth:
                self._message_depth += 1
            elif re.search(r"\b(alert|toast|validation-summary-errors)\b", a.get("class", "")):
                self._message_depth = 1
                self.messages.append("")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "form":
            self._form = None
        elif tag == "textarea":
            self._area = None
        elif tag == "div" and self._message_depth:
            self._message_depth -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._area and self._form is not None:
            self._form["fields"][self._area] += data
        if self._message_depth:
            self.messages[-1] += data

    def form(self, handler=None, field=None):
        for form in self.forms:
            targets = [form["action"]] + form["buttons"]
            if handler and not any(re.search(r"handler=%s$" % handler, target) for target in targets):
                continue
            if field and field not in form["fields"] and field not in form["options"]:
                continue
            return form
        return None

    def errors(self):
        return " | ".join(filter(None, (re.sub(r"\s+", " ", m).strip() for m in self.messages)))


# --- Backoffice -------------------------------------------------------------------------------------

class Backoffice:
    def __init__(self, url, insecure=False):
        self.url = url.rstrip("/")
        self.credentials = None
        self.context = ssl.create_default_context()
        if insecure:
            self.context.check_hostname, self.context.verify_mode = False, ssl.CERT_NONE
        self._new_session()

    def _new_session(self):
        jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar),
                                                  urllib.request.HTTPSHandler(context=self.context))

    def request(self, path, data=None, headers=None, timeout=300):
        """Returns (status, final path, body bytes)."""
        url = urllib.parse.urljoin(self.url + "/", path)
        if urllib.parse.urlsplit(url)[:2] != urllib.parse.urlsplit(self.url)[:2]:
            fail(f"unexpected address outside the backoffice: {url}")
        request = urllib.request.Request(url, data=data, headers=headers or {})
        try:
            with self.opener.open(request, timeout=timeout) as response:
                return response.status, urllib.parse.urlsplit(response.geturl()).path, response.read()
        except urllib.error.HTTPError as error:
            return error.code, urllib.parse.urlsplit(error.geturl() or url).path, error.read()

    def page(self, path):
        status, final, body = self.request(path)
        if final.startswith("/signin"):
            fail("the backoffice session is closed. Run the script again.")
        return status, Page(body.decode("utf-8", "replace"))

    def post(self, action, fields):
        status, final, body = self.request(action, urllib.parse.urlencode(fields).encode(),
                                           {"Content-Type": "application/x-www-form-urlencoded"})
        if final.startswith("/signin"):
            fail("the backoffice session is closed. Run the script again.")
        return status, final, body

    def upload(self, action, fields, filename, content):
        """Multipart form with one JSON file in the field FileUpload."""
        boundary = "----MyDU" + uuid.uuid4().hex
        parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="FileUpload"; filename="{filename}"\r\n'
                     f"Content-Type: application/json\r\n\r\n".encode() + content + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        status, final, body = self.request(action, b"".join(parts), {"Content-Type": f"multipart/form-data; boundary={boundary}"})
        if status == 413:
            fail("the web server refuses the file (error 413). In nginx/conf.d, set client_max_body_size 100M; for the backoffice port, then restart nginx.")
        if final.startswith("/signin"):
            fail("the backoffice session is closed. Run the script again.")
        return status, final, body

    def login(self):
        self._new_session()
        status, _, body = self.request("/signin", timeout=20)
        form = Page(body.decode("utf-8", "replace")).form(field="username")
        if status != 200 or form is None:
            fail(f"no backoffice sign-in page at {self.url} (status {status}).")
        fields = dict(form["fields"], username=self.credentials[0], password=self.credentials[1])
        self.request(form["action"] or "/signin/?handler=Login", urllib.parse.urlencode(fields).encode(),
                     {"Content-Type": "application/x-www-form-urlencoded"})
        return not self.request("/constructs/import/")[1].startswith("/signin")

    # Constructs

    def construct_title(self, construct_id):
        """Name of a construct, or None if the id is free."""
        status, page = self.page(f"/constructs/{construct_id}/")
        return page.title.rsplit(" - ", 1)[0].strip() if status == 200 and " - " in page.title else None

    def construct_corner(self, construct_id):
        """Corner of a construct in universe coordinates, or None if it sits on another construct."""
        status, page = self.page(f"/constructs/{construct_id}/teleportation/")
        form = page.form(handler="CustomPosition") if status == 200 else None
        if form is None or form["fields"].get("parentId", "") not in ("", "0"):
            return None
        try:
            return [float(form["fields"][k].replace(",", ".")) for k in ("posX", "posY", "posZ")]
        except (KeyError, ValueError):
            return None

    def export_construct(self, construct_id):
        status, page = self.page(f"/constructs/{construct_id}/")
        form = page.form(handler="ExportConstruct") if status == 200 else None
        if form is None:
            fail(f"construct {construct_id} cannot be exported.")
        _, _, body = self.post(form["action"], form["fields"])
        return json.loads(body)

    def import_construct(self, content, filename, **options):
        _, page = self.page("/constructs/import/")
        form = page.form(handler="Import")
        if form is None:
            fail("the construct import form was not found. Is your MyDU version too old?")
        fields = {k: v for k, v in form["fields"].items() if k not in form["checkboxes"]}
        fields.update(options)
        status, final, body = self.upload(form["action"], fields, filename, json.dumps(content, separators=(",", ":")).encode())
        found = re.match(r"/constructs/(\d+)/", final)
        if status != 200 or not found:
            fail(f"import of {filename} refused (status {status}). {Page(body.decode('utf-8', 'replace')).errors()[:300]}")
        return int(found[1])


# --- Steps ------------------------------------------------------------------------------------------

def choose_place(bo, args, planet):
    """Free construct id and free position."""
    print("Looking for a free id and a free position...")
    names = {}
    for construct_id in range(1, LAST_ID + 1):
        title = bo.construct_title(construct_id)
        if title is not None:
            names[construct_id] = title
        if construct_id % 25 == 0:
            print(f"\r  {construct_id}/{LAST_ID}", end="", flush=True)
    print()
    same = [i for i, name in names.items() if name == args.name]
    if same:
        fail(f"{args.name} is already installed on this server, with construct id {same[0]}. Use --name to install a second copy.")
    if args.id is not None:
        if args.id in names:
            fail(f'id {args.id} is already used by "{names[args.id]}". Remove --id to get a free one.')
        planet_id = args.id
    else:
        planet_id = next((i for i in range(FIRST_ID, LAST_ID + 1) if i not in names), None)
        if planet_id is None:
            fail(f"no free construct id between {FIRST_ID} and {LAST_ID}.")

    half = planet["size"] / 2
    corners = {i: corner for i in names for corner in [bo.construct_corner(i)] if corner}
    default = args.position or [planet["position"][axis] + half for axis in "xyz"]

    def blocking(center):
        corner = [c - half for c in center]
        return [i for i, other in corners.items() if math.dist(corner, other) < MIN_DISTANCE]

    def describe(center):
        return "too close to " + ", ".join(f"{names[i]} ({i})" for i in blocking(center)[:4])

    center = default
    if blocking(default):
        if args.position:
            fail(f"--position is {describe(default)}. Planet centers must be at least {MIN_DISTANCE // 1000} km apart.")
        print(f"  Default position taken, {describe(default)}.")
        center = nearest_free_center(default, blocking)
    while not args.position:
        if center:
            print("  Free position (center of the planet): " + " ".join(f"{v:.0f}" for v in center))
        answer = ask("  Press Enter to use it, or type another one (X Y Z, or ::pos{0,0,X,Y,Z}): ")
        if not answer and center:
            break
        try:
            wanted = parse_position(answer)
        except ValueError as error:
            print(f"  {error}")
            continue
        if not blocking(wanted):
            center = wanted
            break
        print(f"  Not possible: {describe(wanted)}.")
    return planet_id, center


def nearest_free_center(default, blocking):
    for ring in range(1, 21):
        steps = range(-ring, ring + 1)
        shell = [(x, y, z) for x in steps for y in steps for z in steps if max(abs(x), abs(y), abs(z)) == ring]
        for offset in sorted(shell, key=lambda o: math.hypot(*o)):
            center = [c + o * STEP for c, o in zip(default, offset)]
            if not blocking(center):
                return center
    return None


def parse_position(text):
    """Accepts "X Y Z", "X, Y, Z" and the in-game format ::pos{0,0,X,Y,Z}. Universe coordinates, in meters."""
    game = re.fullmatch(r"\s*::pos\{(.*)\}\s*", text)
    try:
        values = [float(v) for v in re.split(r"[\s,;]+", (game[1] if game else text).strip())]
    except ValueError:
        values = []
    if game and len(values) == 5:
        if values[1] != 0:
            raise ValueError("This position is on a planet. Take one in space: it must start with ::pos{0,0,")
        values = values[2:]
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise ValueError("Three numbers are expected: X Y Z, in meters.")
    return values


def install_planet(bo, planet, planet_id, center, name):
    planet = copy.deepcopy(planet)
    half = planet["size"] / 2
    planet["header"].update(constructIdHint=planet_id, prettyName=name, uniqueIdentifier="generated/" + name)
    planet["planetProperties"]["description"]["displayName"] = name
    planet["position"] = {axis: value - half for axis, value in zip("xyz", center)}
    if bo.construct_title(planet_id) is not None:       # "replace" is needed to choose the id: never use it on someone else's construct
        fail(f"id {planet_id} has been taken in the meantime. Delete {os.path.basename(STATE)} and run the script again.")
    found = bo.import_construct(planet, "earth.json", forceId=str(planet_id), isUser="true", replace="true")
    if found != planet_id:
        fail(f"the server gave id {found} to the planet instead of {planet_id}. Delete construct {found} in the backoffice.")


def add_to_map(bo, planet_id, name):
    """Entry of the system map: a child of SolarSystemPlanet in the item hierarchy."""
    item = re.sub(r"\W", "", name)

    def items():
        _, page = bo.page("/itemhierarchy/")
        return page, {n: (i, p) for i, n, p in re.findall(r'"Id":"(\d+)","Name":"(\w+)","ParentId":"(\d+)"', page.html)}
    page, known = items()
    if "SolarSystemPlanet" not in known:
        fail("SolarSystemPlanet was not found in the item hierarchy.")
    parent = known["SolarSystemPlanet"][0]
    if item not in known:
        form = page.form(field="definitionName")
        if form is None:
            fail("the item hierarchy form was not found.")
        bo.post("/itemhierarchy/?handler=CreateChildNode", dict(form["fields"], definitionName=item, parentId=parent))
        page, known = items()
    if item not in known or known[item][1] != parent:
        fail(f"the map entry {item} could not be created.")
    address = f"/itemhierarchy/definition/{known[item][0]}/false"
    _, page = bo.page(address)
    form = page.form(field="yaml")
    if form is None:
        fail(f"the map entry {item} cannot be edited.")
    yaml = f"{item}:\n  parent: SolarSystemPlanet\n  constructId: {planet_id}\n  moonsConstructId: []\n  maxStaticAltitude: 4500\n"
    bo.post(address + "/?handler=Save", dict(form["fields"], yaml=yaml))
    _, page = bo.page(address)
    if f"constructId: {planet_id}" not in page.form(field="yaml")["fields"]["yaml"]:
        fail(f"the map entry {item} was not saved.")


def market_from_template(template, market, planet_id, index):
    """A copy of the server's own Alioth market, moved to Earth."""
    data, hint = copy.deepcopy(template), planet_id * 1000 + index
    data["fixtureheader"].update(PrettyName=market["name"], Construct={"ConstructId": hint}, Dependencies={"ConstructDependencies": [planet_id]})
    data["serverProperties"] = {"creatorId": {"playerId": 0, "organizationId": 0}, "isFixture": True}
    data["header"] = {"uniqueIdentifier": f"earthMarkets/{hint}", "constructIdHint": hint, "prettyName": market["name"], "folder": "earthMarkets"}
    data["parentId"], data["position"], data["rotation"] = planet_id, market["position"], market["rotation"]
    for cell in data["cells"]:
        cell["oid"] = {"$numberLong": str(hint)}
    return data


def install_markets(bo, markets, planet_id, state, args):
    missing = [m for m in markets if m["name"] not in state["markets"]]
    if not missing:
        return
    template = bo.export_construct(args.template)
    name = (template.get("header") or {}).get("prettyName") or (template.get("fixtureheader") or {}).get("PrettyName") or ""
    if "market" not in name.lower() or template.get("size") != 512 or not template.get("cells"):
        fail(f'construct {args.template} ("{name}") is not the expected market. Give the id of "Market Alioth 16" with --template.')
    for index, market in enumerate(markets, 1):
        if market["name"] in state["markets"]:
            continue
        data = market_from_template(template, market, planet_id, index)
        state["markets"][market["name"]] = bo.import_construct(data, "market.json", baseId=str(planet_id), owner=str(APHELIA))
        save_state(state)
        print(f"  {market['name']}: construct {state['markets'][market['name']]}")


def install_orders(server, planet_id):
    """Bot orders: the server reads data/market_orders/<planet id>.csv for every market of the planet."""
    source = os.path.join(HERE, "market_orders.csv")
    if server:
        folder = os.path.join(server, "data", "market_orders")
        target = os.path.join(folder, f"{planet_id}.csv")
        if not os.path.isdir(folder):
            fail(f"{folder} does not exist. Is --server the MyDU folder?")
        if os.path.exists(target):
            print(f"  {target} already exists: kept as it is.")
            return
        try:
            shutil.copyfile(source, target)
            print(f"  Written: {target}")
            return
        except PermissionError:
            print("  This account cannot write there.")
    print(f"\n  Copy this file to your server, under this exact name:\n    from  {source}\n    to    <MyDU folder>/data/market_orders/{planet_id}.csv")
    ask("  Press Enter when it is done (without it, the markets stay empty). ")


def compose(server):
    for command in (["docker", "compose"], ["docker-compose"]):
        try:
            if subprocess.run(command + ["version"], cwd=server, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                return command
        except FileNotFoundError:
            pass
    return None


def restart(server):
    command = compose(server) if server else None
    if command and confirm("  Restart the whole server now? Connected players will be disconnected."):
        def run(*arguments):
            if subprocess.run(command + list(arguments), cwd=server).returncode != 0:
                fail(f"docker failed on: {' '.join(arguments)}. Restart the server yourself, then run the script again.")
        run("down")
        run("up", "-d", *CORE_SERVICES)
        for _ in range(60):
            if subprocess.run(command + ["exec", "-T", "postgres", "pg_isready", "-U", "postgres"], cwd=server,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                break
            time.sleep(2)
        time.sleep(5)
        run("up", "-d", *GAME_SERVICES)
        time.sleep(5)
        run("up", "-d")
        return
    ask("  Restart the whole server yourself (scripts/down then scripts/up), then press Enter. ")


def wait_for_planet(bo, planet_id):
    """After a restart: sign in again, and wait until the server knows the planet."""
    print("  Waiting for the server...", end="", flush=True)
    for _ in range(120):
        try:
            if bo.login():
                status, page = bo.page("/territories/addnew/")
                form = page.form(field="planetId") if status == 200 else None
                if form and str(planet_id) in form["options"]["planetId"]:
                    print(" ready.")
                    return
        except (InstallError, OSError):
            pass
        print(".", end="", flush=True)
        time.sleep(5)
    print()
    fail("the server does not list the planet after 10 minutes. Check that it is running, then run the script again.")


def protect_territories(bo, markets, planet_id, name):
    """The tiles under the markets belong to Aphelia, so that nobody can claim them."""
    owner = {"playerId": APHELIA, "organizationId": 0}
    territories = [{"specialOwner": "Aphelia", "territory": {
        "planetId": planet_id, "tileIndex": tile["tileIndex"], "ownerId": owner, "itemType": TERRITORY_UNIT, "position": tile["position"],
        "name": market["name"], "buildDate": {"networkTime": 0}, "welcomesVisitors": False, "balance": 0,
        "expiresAt": {"networkTime": 32503680000000}, "keyExpiration": {"networkTime": 0}, "headquarters": False}}
        for market in markets for tile in market["tiles"]]
    content = {"fixtureheader": {"Kind": {"Type": 5, "Version": 0}, "PrettyName": f"{name}({planet_id}) territories", "Dependencies": {"ConstructDependencies": []},
                                 "Construct": None, "Player": None, "Territories": {"PlanetId": planet_id, "PlanetName": name}},
               "PlanetName": name, "PlanetId": planet_id, "territories": territories}
    _, page = bo.page("/territories/")
    form = page.form(handler="Import")
    if form is None:
        fail("the territory import form was not found.")
    status, _, body = bo.upload(form["action"], form["fields"], "Earth.json", json.dumps(content).encode())
    if status != 200:
        fail(f"the territories were refused (status {status}). {Page(body.decode('utf-8', 'replace')).errors()[:300]}")
    _, page = bo.page("/territories/?" + urllib.parse.urlencode({"search": "Market Buenos Aires", "pageSize": 20}))
    if "Market Buenos Aires" not in page.html:
        fail("the territories do not show up in the backoffice.")
    print(f"  {len(territories)} tiles now belong to Aphelia.")


def seed_markets(bo):
    _, page = bo.page("/markets/")
    form = page.form(handler="Seed")
    if form is None:
        fail("the Seed button was not found on the Markets page.")
    action = next(b for b in form["buttons"] if b.endswith("handler=Seed"))
    status, _, _ = bo.post(action, form["fields"])
    if status != 200:
        fail(f"the seed was refused (status {status}).")
    for _ in range(120):
        time.sleep(3)
        _, page = bo.page("/markets/")
        if "Import in progress" not in page.html:
            return
    fail("the seed is still running after 6 minutes. Check the Markets page of the backoffice.")


# --- Main -------------------------------------------------------------------------------------------

STATE = os.path.join(HERE, "install_state.json")


def save_state(state):
    with open(STATE, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=2)


def ask(question):
    try:
        return input(question).strip()
    except EOFError:
        fail("this step needs an answer. Run the script in a terminal.")


def confirm(question):
    return ask(question + " [y/N] ").lower() in ("y", "yes")


def is_private(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_private
    except ValueError:
        return False


def connect(args):
    """MyDU comes with a self-signed certificate: accepted on a private address, otherwise only with --insecure."""
    if not args.url.startswith("https://") and not is_private(args.url):
        fail("the password would travel in clear text. Use an https:// address.")
    bo = Backoffice(args.url, args.insecure)
    try:
        bo.request("/signin", timeout=20)
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLCertVerificationError):
            fail(f"cannot reach the backoffice at {args.url}: {error.reason}")
        if not is_private(args.url):
            fail("the certificate of this address cannot be verified. If it is your own server with a self-signed certificate, add --insecure.")
        print("Self-signed certificate on a private address: accepted.")
        bo = Backoffice(args.url, True)
    except OSError as error:
        fail(f"cannot reach the backoffice at {args.url}: {error}")
    print(f"Backoffice: {args.url}")
    for _ in range(3):
        bo.credentials = (args.user or ask("Backoffice user name: "), getpass.getpass("Password (not shown, not saved): "))
        if bo.login():
            return bo
        print("Sign-in refused.")
    fail("sign-in failed three times.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--server", metavar="FOLDER", help="MyDU folder (the one with docker-compose.yml), to copy the market orders and restart the server")
    parser.add_argument("--url", default="https://localhost:12000", help="backoffice address (default: %(default)s)")
    parser.add_argument("--user", help="backoffice user name (asked if missing)")
    parser.add_argument("--name", default="Earth", help="name of the planet (default: %(default)s)")
    parser.add_argument("--id", type=int, help="construct id of the planet (default: first free one from %d)" % FIRST_ID)
    parser.add_argument("--position", metavar="POS", help='center of the planet, "X Y Z" in meters or "::pos{0,0,X,Y,Z}". '
                        "If missing, the script proposes a free one and lets you type another")
    parser.add_argument("--template", type=int, default=150026, help='construct id of "Market Alioth 16", copied for each market (default: %(default)s)')
    parser.add_argument("--no-markets", action="store_true", help="planet only, without the markets and their territories")
    parser.add_argument("--insecure", action="store_true", help="accept a self-signed certificate on a public address")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 _-]{0,40}", args.name):
        fail("--name: letters, digits and spaces only.")
    if args.position:
        try:
            args.position = parse_position(args.position)
        except ValueError as error:
            fail(f"--position: {error}")
    if args.server:
        args.server = os.path.abspath(args.server)
        if not os.path.exists(os.path.join(args.server, "docker-compose.yml")):
            fail(f"no docker-compose.yml in {args.server}. --server must be the MyDU folder.")

    with gzip.open(os.path.join(HERE, "earth.json.gz"), "rt", encoding="utf-8") as file:
        planet = json.load(file)
    with open(os.path.join(HERE, "markets.json"), encoding="utf-8") as file:
        markets = [] if args.no_markets else json.load(file)["markets"]

    state = {}
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as file:
            state = json.load(file)
        if (state.get("url"), state.get("name")) != (args.url, args.name):
            fail(f"{os.path.basename(STATE)} belongs to another installation ({state.get('name')} on {state.get('url')}). Delete it to start a new one.")
        if state.get("finished"):
            fail(f"this installation is already finished. Delete {os.path.basename(STATE)} to start a new one.")
        print(f"Continuing the installation of {state['name']} (id {state['id']}).")

    bo = connect(args)
    if not state:
        planet_id, center = choose_place(bo, args, planet)
        print(f"\n{args.name} will get id {planet_id}, center " + " ".join(f"{v:.0f}" for v in center) + ".")
        if markets:
            print(f"{len(markets)} markets will be added. At the end, the bot orders of ALL the markets of the server are recreated.")
        print("The server must be restarted once.")
        if not confirm("Have you made a backup, and can we start?"):
            print("Nothing was changed.")
            return
        state = {"url": args.url, "name": args.name, "id": planet_id, "center": center, "done": [], "markets": {}}
        save_state(state)
    planet_id = state["id"]

    def step(key, label, action):
        if key in state["done"]:
            return
        print(f"\n> {label}")
        action()
        state["done"].append(key)
        save_state(state)

    step("planet", "Planet (about 20 seconds)", lambda: install_planet(bo, planet, planet_id, state["center"], args.name))
    step("map", "System map", lambda: add_to_map(bo, planet_id, args.name))
    if markets:
        step("markets", "Markets (about 2 minutes)", lambda: install_markets(bo, markets, planet_id, state, args))
        step("orders", "Market orders", lambda: install_orders(args.server, planet_id))
    step("restart", "Restart", lambda: restart(args.server))
    if markets:
        wait_for_planet(bo, planet_id)
        step("territories", "Territories", lambda: protect_territories(bo, markets, planet_id, args.name))
        step("seed", "Bot orders", lambda: seed_markets(bo))
    state["finished"] = True
    save_state(state)
    print(f"\nDone. {args.name} is construct {planet_id}." + (" Its markets are open." if markets else ""))


if __name__ == "__main__":
    try:
        main()
    except InstallError as error:
        sys.exit(f"\nERROR: {error}")
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command again to continue.")
