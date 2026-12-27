from kcheck import *

c = Checker()
ns = "q25-town"
up = lambda n: "nginx" in curl(f"http://{n}.q25-town/")[1]
ok = wait_until(lambda: up("brewery"), 12)
c.check("the website that was offline answers again", ok, "one of the three Services still does not answer", weight=4)
c.check("the other two websites still answer", ok and up("bakery") and up("butcher"), "bakery or butcher does not answer" if ok else "checked once the broken website answers", weight=2)
img = {n: jp(container(get("deploy", n, ns)), "image") for n in ("bakery", "brewery", "butcher")}
c.check("today's version is still in use", ok and set(img.values()) == {"nginx:1.27-alpine"}, f"images={img}" if ok else "checked once the broken website answers", weight=2)
t = (read("cause.txt") or "").lower()
c.check("cause.txt explains the cause", "brewery" in t and ("selector" in t or "select" in t or "label" in t),
        "name the shop, and say what does not match between the Service and the Pods" if t else "cause.txt is missing or empty", weight=2)
c.done()
