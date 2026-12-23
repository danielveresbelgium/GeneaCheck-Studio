"""Run from the repository root with python -m docs.core-api.example."""
from pathlib import Path
from tempfile import TemporaryDirectory
from app.api import Core, Evidence, Submission, ALL

with TemporaryDirectory() as folder:
    path = Path(folder) / "sample.gcs"
    ged = path.with_suffix(".ged")
    ged.write_text("""0 HEAD
1 GEDC
2 VERS 7.0
0 @A@ INDI
1 NAME Ada /Hart/
1 DEAT
2 DATE ABT 1900
1 FAMC @F@
0 @M@ INDI
1 NAME Mia /Hart/
1 FAMS @F@
0 @F@ FAM
1 WIFE @M@
1 CHIL @A@
0 @S@ SOUR
1 TITL Fictional register
0 TRLR
""", encoding="utf8")
    with Core(path, ALL, gedcom=ged) as host:
        assert host.integrity()
    with Core(path) as reader:
        who = reader.search("Ada")[0]["id"]
        assert reader.relatives(who, "parent", 4)[0]["id"] == "@M@"
        print(reader.search(tag="SOUR"), reader.context(who))
        quote = "Ada Hart, daughter of Leo Hart, of Test Lane"
        evidence = Evidence("Fictional register", "folio 1", quote,
                            "Original historical record", "2026-12-22",
                            status="accessed", origin="record")
        result = reader.submit(Submission(
            who, "Identify father", "synthetic", "2026-12-22", evidence,
            dict(kind="father", value="Leo Hart", quote=quote,
                 identity="Test Lane matches the address")))
        assert result["revision"] == 2
    with Core(path, ALL) as reviewer:
        # Validate a proposed link without saving it.
        print(reviewer.prepare("father", id=who, family="@F@",
                               people=[dict(first="Leo", last="Hart")])["diff"])
        reviewer.review(0, 2, "Accepted", "Compared household and address", family="@F@")
        preview = reviewer.prepare("import", indices=[0], revision=3)
        print(preview["diff"], preview["warnings"])
        assert reviewer.project()["revision"] == 3
