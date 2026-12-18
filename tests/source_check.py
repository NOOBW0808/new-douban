"""Exercise offline source preparation without network access or existing files."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts import clean, collect


def page(subject="9001"):
    comments = "".join(
        f'<div class="comment-item" data-cid="{i}"><span class="short">短评 {i}</span></div>'
        for i in range(1, 6)
    )
    return f"""<!doctype html><html><head><title>离线测试</title>
      <link rel="canonical" href="https://movie.douban.com/subject/{subject}/">
      </head><body><h1><span property="v:itemreviewed"> 测试 Café </span>
      <span class="year">(2026)</span></h1><div id="info">
      <span property="v:initialReleaseDate">2026-01-02(中国大陆)</span>
      <a rel="v:directedBy">导演甲</a><a rel="v:directedBy">导演乙</a>
      <span property="v:genre">剧情</span><span property="v:genre">喜剧</span></div>
      <span property="v:summary">第一段\n 第二段</span>
      <span property="v:average">7.5</span><meta property="v:worst" content="2">
      <meta property="v:best" content="10"><div id="hot-comments">{comments}</div>
      </body></html>""".encode("utf8")


def rejects(label, action):
    try:
        action()
    except ValueError:
        print("PASS", label)
    else:
        raise AssertionError(label)


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    with TemporaryDirectory(prefix="newdouban-source-") as directory:
        root = Path(directory)
        raw = page()
        collect.archive(raw, "https://movie.douban.com/subject/9001/",
                        "2000-01-01T00:00:00+00:00", "offline", root,
                        time_source="file_mtime_utc")
        folder = root / "9001"
        inspected = collect.inspect(folder)
        movie = clean.normalize(inspected)
        assert not inspected["missing"]
        assert movie["title"] == "测试 Café"
        assert movie["year"] == 2026
        assert movie["releases"] == [dict(date="2026-01-02", label="中国大陆", kind="地区")]
        assert movie["directors"] == ["导演甲", "导演乙"]
        assert movie["genres"] == ["剧情", "喜剧"]
        assert movie["summary"] == "第一段\n第二段"
        assert movie["rating"] == dict(value=7.5, worst=2, best=10, source="HTML")
        assert len(movie["comments"]) == 5
        print("PASS archive, source metadata, seven fields, NFC, paragraphs and explicit scale")

        rows, issues, counts = clean.clean([folder, folder])
        assert rows == [movie]
        assert counts == dict(raw=2, duplicates=1, rejected=0, movies=1,
                              releases=1, directors=2, genres=2, comments=5)
        assert [issue["category"] for issue in issues] == ["duplicate"]
        print("PASS duplicate archive preserves one complete movie")

        scripts = Path(collect.__file__).resolve().parent
        checked = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(scripts / "collect.py"), "inspect", str(folder)],
            cwd=root, check=True, capture_output=True, text=True, encoding="utf8",
        )
        assert json.loads(checked.stdout)["fields"] == inspected["fields"]
        subprocess.run([sys.executable, "-B", "-c", "import clean; assert callable(clean.clean)"],
                       cwd=scripts, check=True, capture_output=True)
        print("PASS direct collect CLI and direct/package clean imports")

        (folder / "page.html").write_bytes(raw + b"tampered")
        rejects("modified archive fails digest verification", lambda: collect.inspect(folder))
        rows, issues, counts = clean.clean([folder])
        assert not rows and counts["rejected"] == 1 and issues[0]["category"] == "rejected"
        (folder / "page.html").write_bytes(raw)

        bad = deepcopy(inspected)
        bad["fields"]["rating"]["value"] = "11"
        rejects("rating outside the source scale rejected", lambda: clean.normalize(bad))
        bad = deepcopy(inspected)
        bad["fields"]["rating"]["worst"] = None
        rejects("missing source scale is not invented", lambda: clean.normalize(bad))
        bad = deepcopy(inspected)
        bad["missing"] = ["directors"]
        rejects("incomplete parsed fields rejected", lambda: clean.normalize(bad))
        rejects("wrong subject ID rejected", lambda: collect.read_page(raw, "9002"))
        rejects("access-check page rejected", lambda: collect.read_page(
            raw.replace("离线测试".encode(), "验证码".encode()), "9001"))

        collect.archive(page("9002"), "https://movie.douban.com/subject/9002/",
                        "2000-01-01T00:00:00+00:00", "offline", root,
                        time_source="file_mtime_utc")
        rows, issues, counts = clean.clean([folder, root / "9002"])
        assert rows == [movie] and counts["rejected"] == 1
        assert "短评编号" in issues[0]["reason"]
        print("PASS comment source IDs cannot collide between works")
    print("PASS offline source checks; temporary archives removed")


if __name__ == "__main__":
    main()
