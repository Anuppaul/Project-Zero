"""External functional acceptance of the exact RC2 package, using only local fixtures."""
import asyncio, base64, csv, json, os, subprocess as sp, sys, tempfile
from pathlib import Path
from pack import R, NAME, ARCHIVE, build
from verify_release import check_archive, check_tree, sha

PIN = "1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64"

def main(dest):
    rows = []
    def ok(label): rows.append((label, "PASS"))
    archive, summary, expected = build()
    assert archive == (R / "dist" / ARCHIVE).read_bytes() == build()[0]
    assert summary == json.loads((R / "dist/release.json").read_text())
    ok("deterministic package rebuild")
    files, dirs, manifest = check_archive(archive, PIN)
    assert files == expected and len(files) == 91 and len(dirs) == 29
    assert manifest["totals"]["native"] == {"files": 19, "bytes": 90971}
    ok("exact package inventory")
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        sp.run(["tar", "-xzf", str(R / "dist" / ARCHIVE), "-C", td,
                "--no-same-owner", "--same-permissions"], check=True)
        root = base / NAME
        check_tree(root, files, dirs)
        for name, (data, mode) in sorted(files.items()):
            p = root / name
            assert p.read_bytes() == data and p.stat().st_mode & 0o777 == mode
            ok("installed:" + name)
        assert not any(p in files for p in ("r27a/author.py", "r27a/server.py", "r24b/server.py"))
        ok("successor host layout")
        env = dict(os.environ, PYTHONPATH="", PYTHONDONTWRITEBYTECODE="1")
        def native(path, args=(), data=b""):
            p = sp.run([root / path, *args], input=data, cwd=base,
                       env=env, capture_output=True, timeout=20)
            assert p.returncode == 0 and not p.stderr, (path, p.returncode, p.stderr)
            return p.stdout
        def read(path): return (root / path).read_bytes()
        for folder, stem, catalog in [
            ("r26a", "v10", "r26a/fixtures/catalog.pzc"),
            ("r26b", "relay", "r26b/fixtures/services.pzc"),
            ("r26c", "mirror", "r26b/fixtures/services.pzc"),
            ("r27a", "v2", "r26b/fixtures/services.pzc"),
            ("r24d", "v2", "r26b/fixtures/services.pzc"),
        ]:
            prefix = folder + "/fixtures/" + stem
            got = native("r26a/pz-sdk", [sha(read(catalog))], read(prefix + ".pzs"))
            assert got == read(prefix + ".elf"), prefix
            ok("native SDK exact rebuild:" + prefix)
        assert native("r24a/app/logcount-v2", data=b"INFO a\nWARN b\nERROR c\nDEBUG d\nother") == b"info=1\nwarn=1\nerror=1\ndebug=1\nother=1\n"
        ok("LogCount output")
        assert native("r24b/app/byteaudit-v2", data=b"A\n\x00\xff\r") == b"bytes=5\nlf=1\nnul=1\nhigh=1\ncr=1\n"
        ok("ByteAudit output")
        store = base / "notes"; store.mkdir(mode=0o700)
        native("r24c/app/notevault-v2", [str(root / "sdk/bin"), str(store), "put", "1", "42", "package note"])
        assert native("r24c/app/notevault-v2", [str(root / "sdk/bin"), str(store), "get", "1", "42"]) == b"package note"
        ok("NoteVault persistent round trip")
        def cli(*args):
            p = sp.run([sys.executable, "-BS", root / "host/author.py", "--candidate", root, *map(str,args)], cwd=base, env=env, capture_output=True, timeout=20)
            assert p.returncode == 0 and not p.stderr, (p.returncode, p.stdout, p.stderr)
            return json.loads(p.stdout)
        fixture = root / "r27a/fixtures"
        expected_image = read("r27a/fixtures/v2.elf")
        h2 = sha(expected_image)
        assert cli("contract")["catalog_sha256"] == sha(read("r26b/fixtures/services.pzc"))
        ok("packaged CLI contract")
        old = cli("build", fixture / "v1.pzs")
        new = cli("build", fixture / "v2.pzs")
        assert new["sha256"] == h2 and base64.b64decode(new["image_b64"]) == expected_image
        ok("packaged CLI build")
        assert cli("validate", fixture / "v2.elf")["sha256"] == h2
        ok("packaged CLI validate")
        repaired = cli("repair", fixture / "forward.pzp", "--before", old["sha256"], "--after", h2)
        assert base64.b64decode(repaired["image_b64"]) == expected_image
        ok("packaged CLI repair")
        out = base / "artifacts"; out.mkdir(mode=0o700)
        saved = cli("save", fixture / "v2.elf", "--sha256", h2, "--out", out)
        assert Path(saved["path"]).read_bytes() == expected_image and saved["executed"] is False
        ok("packaged CLI save")
        async def mcp():
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
            output = base / "mcp"; output.mkdir(mode=0o700)
            params = StdioServerParameters(command=sys.executable, args=["-B",str(root/"host/server.py"),"--candidate",str(root),"--out",str(output)],env=env,cwd=str(base))
            enc = lambda b: base64.b64encode(b).decode()
            wire = {"version":"PZ-BGF/1","target":"linux-x86_64-elf","size":len(expected_image),"records":["h"+expected_image.hex()]}
            async with stdio_client(params) as (rx, tx):
                async with ClientSession(rx, tx) as session:
                    await session.initialize()
                    assert {t.name for t in (await session.list_tools()).tools} == {"pz_contract","pz_validate","pz_save","pz_author_contract","pz_author_build","pz_author_validate","pz_author_repair","pz_author_save"}
                    ok("packaged MCP tool discovery")
                    async def call(name,args):
                        r = await session.call_tool(name,args)
                        assert not r.isError, (name,r)
                        return r.structuredContent if r.structuredContent is not None else json.loads(r.content[0].text)
                    for name,args,field,wanted in [
                        ("pz_contract",{},"receiver","R24-A native pz-decode"),
                        ("pz_author_contract",{},"catalog_sha256",sha(read("r26b/fixtures/services.pzc"))),
                        ("pz_validate",{"manifest":wire},"sha256",h2),
                        ("pz_author_validate",{"image_b64":enc(expected_image)},"sha256",h2),
                        ("pz_author_build",{"request_b64":enc(read("r27a/fixtures/v2.pzs"))},"sha256",h2),
                        ("pz_author_repair",{"patch_b64":enc(read("r27a/fixtures/forward.pzp")),"before_sha256":old["sha256"],"after_sha256":h2},"sha256",h2),
                    ]:
                        assert (await call(name,args))[field] == wanted
                        ok("MCP:" + name)
                    for name,args in [("pz_save",{"manifest":wire,"sha256":h2}),("pz_author_save",{"image_b64":enc(expected_image),"sha256":h2})]:
                        result = await call(name,args)
                        p=Path(result["path"]); assert p.read_bytes()==expected_image
                        p.unlink()
                        ok("MCP:" + name)
        asyncio.run(mcp())
        check_tree(root, files, dirs)
        ok("installed package unchanged after functional tests")
    with Path(dest).open("w", newline="") as f:
        csv.writer(f).writerows([("case","result"), *rows])
    print(f"{len(rows)} RC2 package/SDK functional checks passed")

if __name__ == "__main__":
    main(sys.argv[1])
