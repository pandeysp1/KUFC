import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path("/home/user")
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)
URL = "file://" + str(ROOT / "site" / "index.html")

# hide the hero film for stills: portrait footage crops badly in a 16:9 frame
HIDE_HERO_VIDEO = """
() => { const v = document.getElementById('heroVideo'); if (v) v.style.display = 'none'; }
"""

SECTIONS = [
    ("01-hero", None),
    ("02-stats", "#stats-h"),
    ("03-method", "#method"),
    ("04-honours", "#honours"),
    ("05-players", "#players"),
    ("06-academy", "#academy"),
    ("07-club", "#club"),
    ("08-join", "#join"),
    ("09-footer", "footer"),
]

with sync_playwright() as p:
    b = p.chromium.launch()

    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg.goto(URL)
    pg.wait_for_timeout(1000)
    pg.screenshot(path=str(SHOTS / "00-boot.png"))
    pg.click("#bootskip")
    pg.wait_for_timeout(2000)

    # trigger every reveal
    h = pg.evaluate("document.body.scrollHeight")
    y = 0
    while y < h:
        pg.mouse.wheel(0, 700)
        pg.wait_for_timeout(110)
        y += 700
        h = pg.evaluate("document.body.scrollHeight")
    pg.wait_for_timeout(800)
    pg.evaluate("window.scrollTo(0,0)")
    pg.wait_for_timeout(500)
    pg.evaluate(HIDE_HERO_VIDEO)

    for name, sel in SECTIONS:
        if sel:
            pg.evaluate("""(s) => {
                const el = document.querySelector(s);
                window.scrollTo(0, el.getBoundingClientRect().top + window.pageYOffset - 40);
            }""", sel)
            pg.wait_for_timeout(650)
        pg.screenshot(path=str(SHOTS / (name + ".png")))

    # mobile
    m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                   is_mobile=True, has_touch=True)
    m.goto(URL)
    m.wait_for_timeout(900)
    m.click("#bootskip")
    m.wait_for_timeout(1600)
    m.evaluate(HIDE_HERO_VIDEO)
    m.screenshot(path=str(SHOTS / "m1-hero.png"))
    m.click("#menubtn")
    m.wait_for_timeout(800)
    m.screenshot(path=str(SHOTS / "m2-drawer.png"))
    m.click("#menubtn")
    m.wait_for_timeout(600)
    for name, sel in [("m3-method", "#method"), ("m4-honours", "#honours"),
                      ("m5-players", "#players"), ("m6-join", "#join")]:
        m.evaluate("""(s) => {
            const el = document.querySelector(s);
            window.scrollTo(0, el.getBoundingClientRect().top + window.pageYOffset - 30);
        }""", sel)
        m.wait_for_timeout(800)
        m.screenshot(path=str(SHOTS / (name + ".png")))

    # diagnostics
    errs = []
    e = b.new_page()
    e.on("console", lambda msg: errs.append(msg.type + ": " + msg.text) if msg.type == "error" else None)
    e.on("pageerror", lambda exc: errs.append("pageerror: " + str(exc)))
    e.goto(URL)
    e.wait_for_timeout(2500)
    print("CONSOLE ERRORS:", errs or "none")
    print("hero video playing:", e.evaluate("() => { const v=document.getElementById('heroVideo'); return v ? (!v.paused || v.readyState>0) : 'none'; }"))

    for w in (360, 390, 768, 1024, 1440):
        pg.set_viewport_size({"width": w, "height": 900})
        pg.wait_for_timeout(350)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        cw = pg.evaluate("document.documentElement.clientWidth")
        print(f"viewport {w}: scrollWidth={sw} clientWidth={cw} {'OVERFLOW' if sw > cw + 1 else 'ok'}")

    b.close()
print("shots done")
