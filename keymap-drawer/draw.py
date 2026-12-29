"""config/keymap.keymap から、torabo-tsuki LP(M) の配列でキーマップ図 (keymap.svg) を作る。

必要なもの: pip install keymap-drawer
使い方:     python keymap-drawer/draw.py
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml  # keymap-drawer と一緒にインストールされる

ROOT = Path(__file__).resolve().parent.parent
KEYMAP = ROOT / "config/keymap.keymap"
LAYOUTS = ROOT / "boards/shields/torabo_tsuki_lp/torabo_tsuki_lp_layouts.dtsi"
OUTPUT = ROOT / "keymap-drawer/keymap.svg"

# 図に表示する文字の置き換え（左: keymap-drawer の表示、右: 図での表示）
LABELS = {
    "LANGUAGE 1": "かな",
    "LANGUAGE 2": "英数",
    "BACKSPACE": "BSPC",
    "&mkp MB1": "左 click",
    "&mkp MB2": "右 click",
    "&mkp MB3": "中 click",
    "&mkp MB4": "戻る",
    "&mkp MB5": "進む",
    "&msc SCRL_UP": "wheel ↑",
    "&msc SCRL_DOWN": "wheel ↓",
    "&msc SCRL_LEFT": "wheel ←",
    "&msc SCRL_RIGHT": "wheel →",
    "Gui+TAB": "タスク ビュー",
    "Ctl+Gui+LEFT ARROW": "desk ←",
    "Ctl+Gui+RIGHT ARROW": "desk →",
    "Ctl+Gui+D": "desk 追加",
    "Ctl+Gui+F4": "desk 閉じる",
    "Gui+LEFT ARROW": "snap ←",
    "Gui+DOWN ARROW": "snap ↓",
    "Gui+UP ARROW": "snap ↑",
    "Gui+RIGHT ARROW": "snap →",
    "Sft+Gui+LEFT ARROW": "画面 ←",
    "Sft+Gui+RIGHT ARROW": "画面 →",
}

# キーマップは L サイズの 66 キー分で書かれている。
# M サイズにないキー: 1行目の 12 個と、3行目の中央 2 個
L_KEY_COUNT = 66
NOT_ON_M = {*range(12), 30, 31}
M_POSITIONS = [i for i in range(L_KEY_COUNT) if i not in NOT_ON_M]


def run_keymap(*args):
    # python -m なので、この Python に入っている keymap-drawer が使われる
    subprocess.run([sys.executable, "-m", "keymap_drawer", *map(str, args)], check=True)


def relabel(key):
    if isinstance(key, str):
        return LABELS.get(key, key)
    if isinstance(key, dict):
        return {k: LABELS.get(v, v) if isinstance(v, str) else v for k, v in key.items()}
    return key


def convert_to_m(data):
    """キーマップを M サイズの 52 キーに絞り、表示を置き換える。"""
    # 減速専用レイヤー (slow 1/8 など) はキーがすべて素通しなので描かない
    data["layers"] = {n: k for n, k in data["layers"].items() if not n.startswith("slow ")}

    for name, keys in data["layers"].items():
        if len(keys) != L_KEY_COUNT:
            sys.exit(f"レイヤー {name} のキーが {len(keys)} 個です（{L_KEY_COUNT} 個必要）")
        data["layers"][name] = [relabel(keys[i]) for i in M_POSITIONS]

    # コンボのキー番号も M サイズの番号に直す。M にないキーを使うものは描かない
    combos = []
    for combo in data.get("combos", []):
        positions = combo["p"]
        if all(p in M_POSITIONS for p in positions):
            combo["p"] = [M_POSITIONS.index(p) for p in positions]
            combo["k"] = relabel(combo["k"])
            combos.append(combo)
    if combos:
        data["combos"] = combos
    else:
        data.pop("combos", None)

    # GitHub のライト/ダーク表示に合わせて配色を切り替える
    data["draw_config"] = {"dark_mode": "auto"}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        keymap_yaml = Path(tmp) / "keymap.yaml"
        layouts = Path(tmp) / "layouts.dtsi"

        # 1. キーマップを読み取る
        run_keymap("parse", "-z", KEYMAP, "-o", keymap_yaml)

        # 2. M サイズに合わせる
        data = yaml.safe_load(keymap_yaml.read_text(encoding="utf-8"))
        convert_to_m(data)
        keymap_yaml.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")

        # keymap-drawer がレイアウトを認識できるよう、コピーに compatible を補う
        text, count = re.subn(
            r"(physical_layout_[sml]: physical_layout_\d \{)",
            r'\1 compatible = "zmk,physical-layout";',
            LAYOUTS.read_text(encoding="utf-8"),
        )
        if count != 3:
            sys.exit(f"{LAYOUTS.name} のレイアウト定義を読み取れませんでした")
        layouts.write_text(text, encoding="utf-8")

        # 3. 図を描く
        svg = Path(tmp) / "keymap.svg"
        run_keymap("draw", "-d", layouts, "-l", "physical_layout_m", "-o", svg, keymap_yaml)
        OUTPUT.write_bytes(svg.read_bytes().replace(b"\r\n", b"\n"))
    print(f"{OUTPUT} を作成しました")


if __name__ == "__main__":
    main()
