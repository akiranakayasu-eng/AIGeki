#!/usr/bin/env python3
"""stage.json の立ち位置と動きを script.json / timeline.json の events[].actions に書き込む。

使い方: python3 tools/stage.py plays/kamifusen
- 手書きの plays/<id>/stage.json を読み、検査してから actions に入れる。
- 何度実行しても同じ結果（actions を毎回作り直す）。
- timeline.json があれば、同じ index の items[].actions にも入れる（start_ms は timeline から付く）。
"""
import json, sys, pathlib

DO = {"set", "move", "gesture"}
POSES = {"sit_chair", "sit_floor", "stand", "crouch"}


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    d = pathlib.Path(argv[1])
    script_p, stage_p, tl_p = d / "script.json", d / "stage.json", d / "timeline.json"
    script, stage = load(script_p), load(stage_p)
    roles = {r["id"] for r in script["roles"]}
    n = len(script["events"])
    st = stage["stage"]
    hw = st["width_m"] / 2
    errs = []

    def check_pos(c, where):
        if "x" in c and not (-hw <= c["x"] <= hw):
            errs.append(f"{where}: x={c['x']} が舞台の幅の外")
        if "z" in c and not (0 <= c["z"] <= st["depth_m"]):
            errs.append(f"{where}: z={c['z']} が舞台の奥行きの外")
        if "pose" in c and c["pose"] not in POSES:
            errs.append(f"{where}: pose={c['pose']} は未定義（{sorted(POSES)}）")

    for r, c in stage["initial"].items():
        if r not in roles:
            errs.append(f"initial: 役 {r} が script.json に無い")
        check_pos(c, f"initial {r}")
    for k, c in enumerate(stage["cues"]):
        w = f"cue {k} (event {c.get('event')})"
        if c["role"] not in roles:
            errs.append(f"{w}: 役 {c['role']} が無い")
        if not (0 <= c["event"] < n):
            errs.append(f"{w}: event が範囲外")
        if c["do"] not in DO:
            errs.append(f"{w}: do={c['do']} は未定義")
        check_pos(c, w)
        er = script["events"][c["event"]].get("role") if 0 <= c["event"] < n else None
        if er and er != c["role"]:
            errs.append(f"{w}: 台本のこの event の役は {er}（cue は {c['role']}）")
    if errs:
        sys.exit("\n".join(errs))

    acts = {}
    for c in stage["cues"]:
        a = {k: v for k, v in c.items() if k not in ("event", "note")}
        acts.setdefault(c["event"], []).append(a)
    for i, e in enumerate(script["events"]):
        e["actions"] = acts.get(i, [])
    script["stage"] = {"width_m": st["width_m"], "depth_m": st["depth_m"],
                       "areas": st.get("areas", {}), "initial": stage["initial"]}
    script_p.write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if tl_p.exists():
        tl = load(tl_p)
        for it in tl["items"]:
            it["actions"] = acts.get(it["i"], [])
        tl["stage"] = script["stage"]
        tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"actions を {sum(len(v) for v in acts.values())} 件書き込んだ（{len(acts)} 個のイベント）")


if __name__ == "__main__":
    main(sys.argv)
