#!/usr/bin/env python3
"""逆天魔自用（jinsb插件源）：把多个 jinsb 源合并成一个 repo.json。
只合并源的元数据（packages 列表），插件文件仍指向原源地址，不下载、不执行插件代码。
用法: python3 build_source.py [输出目录]
"""
import json, re, sys, urllib.request, urllib.parse, hashlib
from pathlib import Path

# 用户提供的全部源（目录型地址自动补 repo.json 尝试）
SOURCES = [
 "https://damiienl.github.io/YV5B0Repo/",
 "https://raw.githubusercontent.com/Mr-P0tat00/jinsb-duobar/main/repo.json",
 "https://loberjailed.github.io/Lober26-Source/stable-en.json",
 "https://repo.rin.pink/jinsb/",
 "https://jqjunqi.github.io/jinsb-source/",
 "https://raw.githubusercontent.com/NightVibes33/jinsb/main/public/repo.json",
 "https://raw.githubusercontent.com/Alaaaya/jinsb/add-dockmotion/hosted-source-alaa15/repo.json",
 "https://jond-ie.github.io/jinsb-repo",
 "https://cdn.jsdelivr.net/gh/a2058668308-oss/jinsb-source@915fb3e4fd768be3f0d4c930bc5f3652763e87cb/repo.json",
 "https://jinsb.mommy.wiki/",
 "https://raw.githubusercontent.com/xandergreer/jinsb-source/main/repo.json",
 "https://muse.ai/files/1399552463252340/2129965544364752/v42pqd8stulr2uy2ry2fhedg/repo.json",
 "https://8dcool.github.io/jinsb/",
 "https://nexiumdevv.github.io/nexium-repo/",
 "https://dangdi.dev/jinsb/",
 "https://noahlittle.net/jinsb/",
 "https://minhdepzai11200-hash.github.io/John-Herry-Repo/",
 "https://raw.githubusercontent.com/007over/jinsb-zh/main/repo.json",
 "https://raw.githubusercontent.com/daokethinh-tech/jinsb-thinh/main/repo.json",
 "https://arsh3344.github.io/TrollSpeed-Jinsb-Source/",
 "https://trollstorex.github.io/TrollStoreX-Jinsb-Source/",
 "https://xnucade.github.io/springboard-accents/",
 "https://raw.githubusercontent.com/JayyBG/jinsb-cooltweaks/main/",
 "https://raw.githubusercontent.com/DamiienL/YV5B0Repo/main/repo.json",
 "https://licht.dev/jinsb/repo.json",
 "https://raw.githubusercontent.com/Strezzy/jinsb-tweaks/main/repo.json",
 "https://romashkatea.github.io/jinsb-tweaks/repo.json",
 "https://raw.githubusercontent.com/Bighulu/jinsb-all-in-one/main/repo.json",
]

WANTED = ["Drift","Fluidity","Notisland","GlassIsland","KillControl","Lunajin",
 "Tap to Lock","NetSpeed","Cylinder","ClipLog","Floating Dock","BatteryBuddy",
 "TrollSpeed","dotto","Edge Glow","FaceSkip"]

def candidates(u):
    yield u
    if not u.endswith(".json"):
        base = u if u.endswith("/") else u + "/"
        yield base + "repo.json"

def fetch(u):
    req = urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0 jinsb-source-all"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def ver_key(v):
    parts = re.findall(r"\d+", str(v or ""))
    return tuple(int(x) for x in parts) or (0,)

def has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))

def absolutize(pkg, base_url):
    p = dict(pkg)
    for k in ("file","icon","screenshot","image","url","download"):
        v = p.get(k)
        if isinstance(v, str) and v and not v.startswith(("http://","https://","data:")):
            p[k] = urllib.parse.urljoin(base_url, v)
    for k in ("screenshots","images"):
        if isinstance(p.get(k), list):
            p[k] = [urllib.parse.urljoin(base_url, x) if isinstance(x,str) and not x.startswith(("http://","https://","data:")) else x for x in p[k]]
    return p

def main():
    out = Path(sys.argv[1] if len(sys.argv)>1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    report, best = [], {}
    total_raw = 0
    for src in SOURCES:
        data, used, err = None, None, None
        for cand in candidates(src):
            try:
                raw = fetch(cand)
                d = json.loads(raw.decode("utf-8-sig"))
                if isinstance(d, dict) and isinstance(d.get("packages"), list):
                    data, used = d, cand; break
                err = "不是 packages 格式"
            except Exception as e:
                err = str(e)
        if data is None:
            report.append({"source":src,"ok":False,"error":err})
            print(f"FAIL {src} :: {err}"); continue
        pkgs = data["packages"]; total_raw += len(pkgs)
        report.append({"source":src,"used_url":used,"ok":True,"name":data.get("name"),"count":len(pkgs)})
        print(f"OK   {data.get('name')}  {len(pkgs)} 个  {used}")
        for pkg in pkgs:
            if not isinstance(pkg, dict) or not pkg.get("id"):
                continue
            p = absolutize(pkg, used)
            # 去掉超大内嵌图标数据，避免合并源膨胀（jinsb 源上限 64MB）
            if isinstance(p.get("iconData"), str) and len(p["iconData"]) > 20000:
                del p["iconData"]
            p["_from"] = data.get("name") or used
            # 同 id 只留一份：相同删除、留最新版（版本号最高优先），同版本再优先中文版/字段更全
            score = (ver_key(p.get("version")),
                     1 if has_cjk(p.get("description")) or has_cjk(p.get("name")) else 0,
                     1 if "-zh" in str(p.get("version") or "") else 0,
                     0 if "\n" in (p.get("name") or "") else 1,
                     len(p))
            cur = best.get(p["id"])
            if cur is None or score > cur[0]:
                best[p["id"]] = (score, p)
    packages = []
    for _, p in best.values():
        src_name = p.pop("_from")
        desc = (p.get("description") or "").strip()
        p["description"] = (desc + f" 〔源：{src_name}〕").strip()
        packages.append(p)
    packages.sort(key=lambda p: ((p.get("section") or "其它"), (p.get("name") or "").lower()))
    # 防坏保护：太多源临时抓不到时不覆盖旧 repo.json，避免大全被刷少
    ok_count = sum(1 for r in report if r["ok"])
    if ok_count < 20 or len(packages) < 300:
        print(f"中止更新：成功源 {ok_count}/{len(SOURCES)}，插件 {len(packages)}，保留旧 repo.json 不覆盖")
        sys.exit(1)
    merged = {
        "name": "逆天魔自用",
        "description": f"汇总 {sum(1 for r in report if r['ok'])}/{len(SOURCES)} 个源、去重后 {len(packages)} 个插件（原始共 {total_raw} 条）。插件文件仍从原源下载，保留原作者署名。同 id 只保留最新版（相同删除，同版本优先中文版）。",
        "packages": packages,
    }
    (out/"repo.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    (out/"sources-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    # 重点插件核对
    lines = [f"# 逆天魔自用\n\n源 {sum(1 for r in report if r['ok'])}/{len(SOURCES)} 成功，原始 {total_raw} 条，去重后 {len(packages)} 个插件。\n",
             "## 重点插件核对\n"]
    for w in WANTED:
        hits = [p for p in packages if w.lower() in (p.get("name") or "").lower() or w.lower().replace(" ","") in (p.get("id") or "").lower().replace("-","").replace("_","")]
        if hits:
            for h in hits[:4]:
                lines.append(f"- {w}：{h.get('name')} {h.get('version')}（{h.get('author')}）`{h.get('id')}`")
        else:
            lines.append(f"- {w}：未找到")
    lines.append("\n## 各源结果\n")
    for r in report:
        lines.append(f"- {'OK' if r['ok'] else '失败'} {r.get('name') or ''} {r.get('count','')} {r['source']}" + ("" if r["ok"] else f" :: {r.get('error')}"))
    (out/"目录说明.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(f"\n合并完成: {len(packages)} 个插件 (原始 {total_raw}), repo.json {(out/'repo.json').stat().st_size/1024/1024:.2f} MB")
    print("\n".join(lines[:20]))

if __name__ == "__main__":
    main()
