#!/usr/bin/env python3
"""逆天魔自用（jinsb插件源）：把多个 jinsb 源合并成一个 repo.json。
只合并源的元数据（packages 列表），插件文件仍指向原源地址，不下载、不执行插件代码。
用法: python3 build_source.py [输出目录]
"""
import json, re, sys, urllib.request, urllib.parse, urllib.error, hashlib, base64
from concurrent.futures import ThreadPoolExecutor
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
 # 2027-01-02 修复404新增：007over合集新条目 packages 文件未推送（repo.json先行），
 # 加入原作者源作同id可用版兜底（islandVolume/StatusPill/Cask3等）
 "https://raw.githubusercontent.com/slashgohu/jinsb-tweaks/main/repo.json",
 "https://urzex-cool.github.io/AniTime-Source/repo.json",
 "https://raw.githubusercontent.com/Cla33ic/jinsb-tweaks/main/public/repo.json",
 "https://raw.githubusercontent.com/Xiemu129/jinsb-tweaks/main/repo.json",
 "https://raw.githubusercontent.com/mattisklein/jinsb-source/main/repo.json",
 "https://raw.githubusercontent.com/adnan120hz/jinsb-cc-fix/main/public/repo.json",
 "https://raw.githubusercontent.com/linfu7427-hue/jinsb-source/main/repo.json",
 "https://raw.githubusercontent.com/bernardojsm89/jinsb-tweaks/main/repo.json",
 "https://raw.githubusercontent.com/butterflycrusader/jinsb-video-wallpaper/main/public/repo.json",
 "https://justaiden9.github.io/repo.json",
 "https://raw.githubusercontent.com/Afnas-shan/jinsb-source/main/repo.json",
 "https://raw.githubusercontent.com/GZTY959/jinsb-source/main/repo.json",
 "https://raw.githubusercontent.com/H250604/jinsb-source/main/repo.json",
 "https://raw.githubusercontent.com/lxreeeeeeeeenz/LegacyCC/main/LegacyCC_source.json",
 "https://raw.githubusercontent.com/stackrainbow/sunbird-lite/main/source.json",
 "https://raw.githubusercontent.com/QQ127/jinsb-my-source/main/repo.json",
 # 2027-01-02 Ws要求添加：樂樂觀实用源（EdgeMusic/EdgeQuickPanel/NotifShield）
 "https://jinsb-plugins.leguandev.com/repo.json",
 # 2027-01-02 Ws要求添加：冷冷源（冷冷分屏等7个）
 "https://lengleng-split-7s3k.thoughtfulapex13.chatgpt.site/repo.json",
 # 2027-01-02 悬浮窗专业版原作者源：2.9.6（007over汉化版停在2.9.5-zh1，插件内检查更新提示）
 "https://raw.githubusercontent.com/railmila/jinsb-floatwindow-hitbox/main/repo.json",
]

RAW_BASE = "https://raw.githubusercontent.com/wsntmnh/jinsb-source-all/main"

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

def link_status(u):
    """下载链接状态：200可用；404/410为坏链接；其它(403/超时等)不判死，避免误杀。"""
    if not u:
        return None
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0 jinsb-source-all"}, method=method)
            with urllib.request.urlopen(req, timeout=20) as r:
                if method == "GET":
                    r.read(1024)
                return r.status
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return e.code
            if method == "HEAD" and e.code in (405, 501):
                continue
            return e.code
        except Exception:
            if method == "HEAD":
                continue
            return None
    return None

def main():
    out = Path(sys.argv[1] if len(sys.argv)>1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    report, best, img_cand, all_cand = [], {}, {}, {}
    # 上一版数据：某个上游源临时抓不到时，保留它独有的旧插件，避免大全被刷掉
    prev_pkgs, prev_names = [], {}
    try:
        prev_pkgs = json.loads((out/"repo.json").read_text(encoding="utf-8")).get("packages", [])
        for r in json.loads((out/"sources-report.json").read_text(encoding="utf-8")):
            if r.get("name"): prev_names[r["source"]] = r["name"]
    except Exception:
        pass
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
            # 记录同 id 的显示图片候选：优先 icon 链接，其次体积小的 iconData
            cand = None
            if p.get("icon"):
                cand = (0, {"icon": p["icon"]})
            elif isinstance(p.get("iconData"), str) and p["iconData"]:
                cand = (len(p["iconData"]), {"iconData": p["iconData"]})
            if cand and (p["id"] not in img_cand or cand[0] < img_cand[p["id"]][0]):
                img_cand[p["id"]] = cand
            p["_from"] = data.get("name") or used
            # 同 id 只留一份：相同删除、留最新版（版本号最高优先），同版本再优先中文版/字段更全
            score = (ver_key(p.get("version")),
                     1 if has_cjk(p.get("description")) or has_cjk(p.get("name")) else 0,
                     1 if "-zh" in str(p.get("version") or "") else 0,
                     0 if "\n" in (p.get("name") or "") else 1,
                     len(p))
            all_cand.setdefault(p["id"], []).append((score, p))
            cur = best.get(p["id"])
            if cur is None or score > cur[0]:
                best[p["id"]] = (score, p)
    # 抓取失败的源：把上一版里来自该源、且本轮没抓到的插件保留下来
    failed_names = {prev_names[r["source"]] for r in report if not r["ok"] and r["source"] in prev_names}
    carried = 0
    for p in prev_pkgs:
        if p.get("id") in best:
            continue
        m = re.search(r"〔源：(.+?)〕\s*$", p.get("description") or "")
        if m and m.group(1) in failed_names:
            q = dict(p); q["_from"] = m.group(1)
            q["description"] = re.sub(r"\s*〔源：.+?〕\s*$", "", q.get("description") or "")
            best[q["id"]] = ((0,), q); all_cand.setdefault(q["id"], []).append(((0,), q)); carried += 1
    if carried:
        print(f"保留抓取失败源的旧插件 {carried} 个（源：{'、'.join(sorted(failed_names))}）")
    # 本地汉化包（packages-local/*.json）：上游新版未汉化时我们自己汉化放源里。
    # 同 id 按版本号竞争：本地汉化版胜过同版英文版，上游出更新版本时自动让位。
    # 悬浮窗专业版 3.0.0：Ws 2027-01-02 要求只汉化不改功能，本地包 3.0.0-zh1（上游出更高版自动让位）。
    # 微信防撤回提示 1.1.1 / 微信消息时间 1.2.2：Ws 装的是 John-Herry 越南语版，
    # 中文原版同版本号不会触发更新，故本地包升为 -zh1 只汉化不改功能（脚本与原版一致）。
    local_dir = Path(__file__).parent / "packages-local"
    for lf in sorted(local_dir.glob("*.json")) if local_dir.is_dir() else []:
        try:
            lp = json.loads(lf.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"本地汉化包读取失败 {lf.name} :: {e}"); continue
        if not lp.get("id"):
            continue
        entry = {k: lp[k] for k in ("id","name","version","author","description","section","app") if k in lp}
        entry["file"] = f"{RAW_BASE}/packages-local/{lf.name}"
        entry["sha256"] = hashlib.sha256(lf.read_bytes()).hexdigest()
        if lp.get("iconData"):
            entry["iconData"] = lp["iconData"]
        entry["_from"] = "逆天魔自用汉化"
        score = (ver_key(entry.get("version")), 1, 1, 1, 999, 1)
        all_cand.setdefault(entry["id"], []).append((score, entry))
        cur = best.get(entry["id"])
        if cur is None or score > cur[0]:
            best[entry["id"]] = (score, entry)
        print(f"本地汉化包 {entry.get('name')} {entry.get('version')} {lf.name}")
    # 下载链接校验：首选版 file 404/410 时换同id其它源可用版；全坏则剔除该插件，
    # 避免 jinsb 里点获取报404（2027-01-02 islandVolume 等57个007over新条目）。
    # 内嵌 script 型无 file，视为可用。403/超时不判死（可能是限流），保留首选。
    def pkg_url(p):
        return p.get("file") or p.get("download") or p.get("url")
    urls = sorted({pkg_url(p) for cands in all_cand.values() for _, p in cands if pkg_url(p)})
    with ThreadPoolExecutor(max_workers=24) as ex:
        status = dict(zip(urls, ex.map(link_status, urls)))
    fixed, dropped = [], []
    for pid, cands in all_cand.items():
        cands.sort(key=lambda x: x[0], reverse=True)
        chosen = None
        for score, p in cands:
            u = pkg_url(p)
            if not u or status.get(u) not in (404, 410):
                chosen = (score, p); break
        if chosen is None:
            dropped.append(cands[0][1]); best.pop(pid, None)
        else:
            if chosen[1] is not cands[0][1]:
                fixed.append((cands[0][1], chosen[1]))
            best[pid] = chosen
    for old, new in fixed:
        print(f"换可用版 {old.get('name')} {old.get('version')}({old.get('_from')},404) -> {new.get('version')}({new.get('_from')}) {pkg_url(new) or '内嵌script'}")
    for p in dropped:
        print(f"剔除坏链接 {p.get('name')} {p.get('version')} {pkg_url(p)}")
    # sha256 校验：上游偶有文件已更新但 repo.json 里 sha256 未跟上（如007over灵动岛图片5个），
    # 下载200但校验对不上，jinsb 可能拒绝安装。实测实际文件 sha 并修正记录（403/超时不改）。
    def actual_sha(u):
        try:
            req = urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0 jinsb-source-all"})
            with urllib.request.urlopen(req, timeout=25) as r:
                if r.status != 200:
                    return None
                return hashlib.sha256(r.read()).hexdigest()
        except Exception:
            return None
    sha_targets = [p for _, p in best.values() if pkg_url(p) and p.get("sha256")]
    with ThreadPoolExecutor(max_workers=24) as ex:
        actual = dict(zip([pkg_url(p) for p in sha_targets],
                          ex.map(actual_sha, [pkg_url(p) for p in sha_targets])))
    for p in sha_targets:
        act = actual.get(pkg_url(p))
        if act and act != p["sha256"]:
            print(f"修正sha256 {p.get('name')} {p.get('version')} {p['sha256'][:8]}->{act[:8]}")
            p["sha256"] = act
            if isinstance(p.get("file"), str) and "?v=" in p["file"]:
                p["file"] = re.sub(r"\?v=[0-9a-fA-F]+", f"?v={act[:8]}", p["file"])
    packages = []
    for _, p in best.values():
        # 显示图片：本份没有、或 iconData 过大时，用同 id 其它源的图片补
        cand = img_cand.get(p["id"])
        big = isinstance(p.get("iconData"), str) and len(p["iconData"]) > 20000
        if cand and (not (p.get("icon") or p.get("iconData")) or big):
            p.pop("icon", None); p.pop("iconData", None); p.update(cand[1])
        if isinstance(p.get("iconData"), str) and len(p["iconData"]) > 300000:
            del p["iconData"]  # 超大内嵌图才删，避免合并源膨胀（上限 64MB）
        if not (p.get("icon") or p.get("iconData")):
            # 上游本身无图：用仓库里为它生成的图标，没有则用源图标占位，保证都有显示图片
            local_icon = Path(__file__).parent / "icons" / f"{p['id']}.png"
            p["icon"] = f"{RAW_BASE}/icons/{p['id']}.png" if local_icon.is_file() else f"{RAW_BASE}/icon.png"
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
        "icon": f"{RAW_BASE}/icon.png",
        "description": f"汇总 {sum(1 for r in report if r['ok'])}/{len(SOURCES)} 个源、去重后 {len(packages)} 个插件（原始共 {total_raw} 条）。插件文件仍从原源下载（本地汉化包除外），保留原作者署名。同 id 只保留最新版（相同删除，同版本优先中文版）。",
        "packages": packages,
    }
    # 源图标只用 icon 链接（与能正常显示的源一致）；不要加顶层 iconData：
    # jinsb 优先解 iconData 且失败不回退 icon 链接，实测源图标不显示。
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
