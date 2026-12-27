from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a17-crd"
crd = get("crd", "backups.a17.example.com")
c.check("CRD backups.a17.example.com exists", crd is not None, "not found")
n = jp(crd, "spec.names", {}) or {}
c.check("kind Backup, plural backups, singular backup, shortName bk",
        n.get("kind") == "Backup" and n.get("plural") == "backups" and n.get("singular") == "backup" and "bk" in (n.get("shortNames") or []), "spec.names: " + (diff(("kind", n.get("kind"), "Backup"), ("plural", n.get("plural"), "backups"), ("singular", n.get("singular"), "backup"))
             + f" shortNames={n.get('shortNames')} (want bk)")[:180], weight=2)
c.check("scope Namespaced, group a17.example.com", jp(crd, "spec.scope") == "Namespaced" and jp(crd, "spec.group") == "a17.example.com", diff(("scope", jp(crd, "spec.scope"), "Namespaced"), ("group", jp(crd, "spec.group"), "a17.example.com")))
v = next((x for x in jp(crd, "spec.versions", []) or [] if x.get("name") == "v1"), {})
c.check("version v1 served and stored", v.get("served") is True and v.get("storage") is True, diff(("served", v.get("served"), True), ("storage", v.get("storage"), True)) if v else "no version named v1")
sp = jp(v, "schema.openAPIV3Schema.properties.spec", {}) or {}
rd = jp(sp, "properties.retentionDays", {}) or {}
c.check("spec.source is a required string", "source" in (sp.get("required") or []) and jp(sp, "properties.source.type") == "string", f"spec.required={sp.get('required')} (want source), spec.source type={jp(sp,'properties.source.type')!r} (want 'string')", weight=2)
c.check("retentionDays integer, minimum 1, default 7", rd.get("type") == "integer" and rd.get("minimum") == 1 and rd.get("default") == 7, "retentionDays: " + diff(("type", rd.get("type"), "integer"), ("minimum", rd.get("minimum"), 1), ("default", rd.get("default"), 7)), weight=2)
cols = {x.get("jsonPath"): x.get("name") for x in v.get("additionalPrinterColumns", []) or []}
c.check("printer columns Source/Retention", cols.get(".spec.source") == "Source" and cols.get(".spec.retentionDays") == "Retention", f"printer columns={str(cols)[:90]} (want .spec.source as Source, .spec.retentionDays as Retention)")
c.check("decoy CRD widgets.a17.example.com untouched", get("crd", "widgets.a17.example.com") is not None, "decoy CRD was deleted")

cr = get("backups.a17.example.com", "nightly", ns)
c.check("Backup nightly exists", cr is not None, "not found (CRD missing or CR not created)")
c.check("nightly spec.source pvc/data", jp(cr, "spec.source") == "pvc/data", f"nightly spec.source={jp(cr,'spec.source')!r} (want 'pvc/data')")
c.check("nightly stored with defaulted retentionDays 7", jp(cr, "spec.retentionDays") == 7, f"nightly spec.retentionDays={jp(cr,'spec.retentionDays')!r} (want 7)", weight=2)
c.check("Backup broken was not created", cr is not None and get("backups.a17.example.com", "broken", ns) is None, "Backup nightly not found, so rejecting broken cannot be confirmed" if cr is None else "Backup broken exists (it should have been rejected)")
err = read("error.txt") or ""
c.check("error.txt holds the retentionDays validation error", "retentionDays" in err and ("greater than or equal to 1" in err or "minimum" in err.lower() or ">= 1" in err), f"error.txt lacks the retentionDays minimum error: {err[:100]!r}" if err else "error.txt is missing or empty", weight=2)
lines = [l.strip() for l in (read("crds.txt") or "").splitlines() if l.strip()]
c.check("crds.txt lists exactly the group's CRDs, sorted", lines == ["backups.a17.example.com", "widgets.a17.example.com"], f"crds.txt={str(lines)[:90]} (want backups.a17.example.com then widgets.a17.example.com)", weight=2)
ex = read("explain.txt") or ""
c.check("explain.txt describes retentionDays (integer)", "retentionDays" in ex and "integer" in ex.lower(), f"explain.txt lacks retentionDays or its type integer: {ex[:90]!r}" if ex else "explain.txt is missing or empty")
docs = yaml_docs("backup-crd.yaml")
c.check("backup-crd.yaml saved and valid CRD", any(d.get("kind") == "CustomResourceDefinition" and jp(d, "metadata.name") == "backups.a17.example.com" for d in docs), f"backup-crd.yaml holds {[(d.get('kind'), jp(d,'metadata.name')) for d in docs][:3]} (want CRD backups.a17.example.com)" if docs else "backup-crd.yaml is missing or invalid")
c.done()
