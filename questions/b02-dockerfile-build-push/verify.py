import re
import subprocess
from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b02-build"
IMG = "localhost:5001/b02/site:2.0"


def sh(*a):
    try:
        p = subprocess.run(list(a), capture_output=True, text=True, timeout=20)
        return p.returncode, p.stdout
    except Exception:
        return 1, ""


df = read("site/Dockerfile") or ""
lines = [l.strip() for l in df.splitlines() if l.strip() and not l.strip().startswith("#")]
copies = [l.split()[1:] for l in lines if l.upper().startswith("COPY")]
c.check("Dockerfile COPYs public/ to /usr/local/apache2/htdocs/",
        any(len(a) >= 2 and a[0].rstrip("/") in ("public", "./public") and a[-1].rstrip("/") == "/usr/local/apache2/htdocs"
            for a in copies), f"COPY lines={copies} (want public/ copied to /usr/local/apache2/htdocs/)"[:200])
arg_i = next((i for i, l in enumerate(lines) if re.match(r"ARG\s+VERSION=1\.0\s*$", l, re.I)), None)
lab_i = next((i for i, l in enumerate(lines) if re.match(r"LABEL\s+", l, re.I) and "version" in l and "VERSION" in l), None)
c.check("Dockerfile has ARG VERSION=1.0 before LABEL version=$VERSION",
        arg_i is not None and lab_i is not None and arg_i < lab_i, ("no line 'ARG VERSION=1.0'" if arg_i is None else "no 'LABEL version=$VERSION' line" if lab_i is None else "ARG VERSION=1.0 comes after the LABEL line; it must come first") + ("; no 'LABEL version=$VERSION' line" if arg_i is None and lab_i is None else ""))
c.check("Dockerfile has EXPOSE 80", any(re.match(r"EXPOSE\s+80(/tcp)?\s*$", l, re.I) for l in lines), f"EXPOSE lines={[l for l in lines if l.upper().startswith('EXPOSE')]} (want 'EXPOSE 80')"[:200])

rc, out = sh("docker", "inspect", IMG)
try:
    ins = json.loads(out)[0]
except Exception:
    ins = None
c.check("local image localhost:5001/b02/site:2.0 was built with VERSION=2.0 (label version=2.0)",
        jp(ins, "Config|Labels|version") == "2.0", f"image {IMG} not found locally" if ins is None else f"image label version={jp(ins, 'Config|Labels|version')!r} (want '2.0', from --build-arg VERSION=2.0)", weight=2)
c.check("image declares port 80/tcp", "80/tcp" in (jp(ins, "Config.ExposedPorts", {}) or {}), f"image {IMG} not found locally" if ins is None else f"image exposed ports={list(jp(ins,'Config.ExposedPorts',{}) or {})} (want 80/tcp)")

rc, out = sh("curl", "-s", "-m", "5", "localhost:5001/v2/b02/site/tags/list")
try:
    tags = json.loads(out).get("tags") or []
except Exception:
    tags = []
rc, hdr = sh("curl", "-sI", "-m", "5", "-H", "Accept: application/vnd.docker.distribution.manifest.v2+json",
             "-H", "Accept: application/vnd.oci.image.manifest.v1+json", "localhost:5001/v2/b02/site/manifests/2.0")
m = re.search(r"(?i)docker-content-digest:\s*(sha256:[0-9a-f]+)", hdr)
digest = m.group(1) if m else None
local = jp(ins, "RepoDigests", []) or []
c.check("registry has b02/site:2.0 and it is the image built locally", "2.0" in tags and bool(digest) and any(digest in d for d in local),
        f"registry tags for b02/site={tags} (want '2.0'; push the image)"[:200] if "2.0" not in tags else "could not read the digest of b02/site:2.0 from the registry" if not digest else f"registry 2.0 digest {digest[:19]} does not match the local image {IMG} (push it again)", weight=2)

d = get("deploy", "site", ns)
c.check("Deployment site: 2 replicas of localhost:5001/b02/site:2.0",
        d is not None and jp(d, "spec.replicas") == 2 and jp(container(d), "image") == IMG,
        "Deployment site not found in b02-build" if d is None else wrong(("replicas", jp(d,'spec.replicas'), 2), ("image", jp(container(d),'image'), IMG)))
ok = wait_until(lambda: deploy_ready(ns, "site"), 60)
c.check("Deployment site is fully rolled out (2/2 Ready)", bool(ok), "Deployment site not found in b02-build" if d is None else f"not 2/2 rolled out within 60s; readyReplicas={jp(d,'status.readyReplicas',0)}, updatedReplicas={jp(d,'status.updatedReplicas',0)} when first read", weight=2)
svc = get("svc", "site", ns)
c.check("Service site is ClusterIP on port 80 and has 2 endpoints",
        jp(svc, "spec.type") == "ClusterIP" and any(p.get("port") == 80 for p in (jp(svc, "spec.ports", []) or []))
        and len([a for s in (jp(get("endpoints", "site", ns), "subsets", []) or []) for a in s.get("addresses", [])]) == 2,
        "Service site not found in b02-build" if svc is None else wrong(("type", jp(svc,'spec.type'), "ClusterIP"), ("ports", [p.get("port") for p in (jp(svc,'spec.ports',[]) or [])], [80]), other="type and port are right, but the Service does not have exactly 2 ready endpoints (check selector and Pods)"))
okc, body = curl(f"http://site.{ns}.svc/")
c.check("GET / through the Service returns the page (build-me)", okc and "build-me" in body, f"GET http://site.{ns}.svc/ ok={okc} body={body[:80]!r} (want a page containing 'build-me')")
c.check("curl.txt contains the page", "build-me" in (read("curl.txt") or ""), f"curl.txt={(read('curl.txt') or '')[:80]!r} (want the page containing 'build-me'; '' means missing or empty)")
c.done()
