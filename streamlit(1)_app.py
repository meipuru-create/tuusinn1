# -*- coding: utf-8 -*-
"""
OSI参照モデル 障害診断シミュレーター
学内ネットワーク障害のシナリオをランダムに出題し、
診断コマンド風ボタンを使ってL1〜L7のどこに障害があるかを
生徒自身が推理・特定する学習用Webアプリ。
"""

import json
import random
import streamlit as st
import streamlit.components.v1 as components

# ============================================================
# 基本設定
# ============================================================
st.set_page_config(
    page_title="ネットワーク障害診断シミュレーター",
    page_icon="🛠️",
    layout="wide",
)

# ============================================================
# 用語辞典（ポップアップ的にサイドバーの辞典で解説）
# ============================================================
GLOSSARY = {
    "パケット": "ネットワーク上でデータをやり取りするときの、小さく分割された荷物のようなもの。",
    "IPアドレス": "インターネット上の住所にあたる番号。機器を特定するために使われる。",
    "DNS": "ドメイン名（例: example.com）をIPアドレスに変換する『電話帳』のような仕組み。",
    "デフォルトゲートウェイ": "自分のネットワークから外部（インターネット）へ出るときの出入口となる機器（ルーター）。",
    "ポート": "1台のコンピューターの中で、どのアプリ宛の通信かを区別するための『窓口番号』。",
    "セッション": "利用者がログインしてから終了するまでの、一連のやり取りのまとまり。",
    "SSL証明書": "通信を暗号化し、接続先が本物であることを証明するための電子的な身分証。",
    "ファイアウォール": "許可されていない通信を防ぐ、ネットワークの門番のような仕組み。",
    "ホップ": "通信が目的地に届くまでに経由するルーターなどの中継地点の数。",
    "ブロードキャストストーム": "ループした配線などが原因で、通信データが際限なく増え続けてしまう現象。",
}

# ============================================================
# OSI各層の説明（学習用）
# ============================================================
LAYER_INFO = {
    "L1": ("物理層", "ケーブル・電気信号など、物理的な接続そのもの"),
    "L2": ("データリンク層", "同じネットワーク内の機器同士のやり取り（スイッチ等）"),
    "L3": ("ネットワーク層", "異なるネットワーク間の経路選択（ルーティング）"),
    "L4": ("トランスポート層", "ポート番号による通信の管理（TCP/UDP）"),
    "L5": ("セッション層", "接続の開始から終了までの管理（ログイン状態など）"),
    "L6": ("プレゼンテーション層", "データの暗号化・変換・証明書の確認"),
    "L7": ("アプリケーション層", "Webアプリ本体やDNSなど、利用者が直接触れる部分"),
}

LAYER_ORDER = ["L7", "L6", "L5", "L4", "L3", "L2", "L1"]  # 図は上位層が上
ANIM_LAYER_ORDER = ["L1", "L2", "L3", "L4", "L5", "L6", "L7"]  # アニメーションは下位層から上位層へ

# ============================================================
# シナリオ・原因データ
# 各原因ごとに、7つの診断ツールを使った際の結果を定義する。
# ============================================================
SCENARIOS = {
    "situation1": {
        "title": "🌅 シチュエーション①：朝登校したら学内全体からインターネットにつながらない",
        "description": (
            "朝、学校に着いてパソコンを開くと、学内のどこからもインターネットに"
            "接続できません。あちこちのクラスから「ネットがつながらない！」と"
            "苦情が届いています。原因を突き止めましょう。"
        ),
        "causes": {
            "L1": {
                "layer": "L1",
                "title": "ルーターやモデムのケーブル抜け・電源断",
                "cause_text": "主回線のLANケーブルが抜けてしまった（または機器の電源が落ちた）ことが原因です。",
                "results": {
                    "ping": "❌ 異常\nすべての宛先への応答がありません（タイムアウト）。パケットが1つも返ってきません。",
                    "traceroute": "❌ 異常\n最初の中継地点（ホップ1）にすら到達できません。経路の出発点で止まっています。",
                    "dns": "❌ 確認不可\n通信そのものが確立できないため、名前解決の要求すら送れません。",
                    "port": "❌ 確認不可\n相手に到達できないため、ポートの状態を確認できません。",
                    "session": "❌ 確認不可\n接続が確立していないため、セッションの状態を確認できません。",
                    "cert": "❌ 確認不可\n通信路が確立していないため、証明書を取得できません。",
                    "server_load": "❌ 確認不可\nサーバーに到達できないため、負荷状況を取得できません。",
                },
            },
            "L3": {
                "layer": "L3",
                "title": "ルーターのデフォルトゲートウェイ設定ミス",
                "cause_text": "デフォルトゲートウェイのIPアドレス割り当てにミスがあり、外部への経路が失われています。",
                "results": {
                    "ping": "⚠️ 一部異常\n校内ルーターまでは応答あり（正常）。しかし外部アドレスへのpingはすべてタイムアウトします。",
                    "traceroute": "❌ 異常\n校内ルーターの次のホップで止まり、その先に進みません。経路が途切れています。",
                    "dns": "❌ 異常\n外部のDNSサーバーに到達できないため、名前解決に失敗します。",
                    "port": "❌ 確認不可\n対象サーバーに到達できないため、ポートの確認ができません。",
                    "session": "❌ 確認不可\n外部に到達できないため、セッションを開始できません。",
                    "cert": "❌ 確認不可\n通信が成立しないため、証明書を確認できません。",
                    "server_load": "❌ 確認不可\nサーバーに到達できないため、負荷状況を取得できません。",
                },
            },
            "L5": {
                "layer": "L5",
                "title": "認証ゲートウェイのセッション切断",
                "cause_text": "認証サーバーのバグにより、接続のセッション管理が壊れています。",
                "results": {
                    "ping": "✅ 正常\n校内・外部ともに応答は正常です。",
                    "traceroute": "✅ 正常\n目的地まで問題なく到達しています。",
                    "dns": "✅ 正常\n名前解決は正常に成功しています。",
                    "port": "✅ 正常\n通信ポートは正しく開いています。",
                    "session": "❌ 異常\nログイン画面で『セッションが切れました』というエラーが繰り返し発生しています。",
                    "cert": "✅ 正常\n証明書に問題は見つかりません。",
                    "server_load": "✅ 正常\nCPU・メモリ使用率は正常範囲内です。",
                },
            },
            "L6": {
                "layer": "L6",
                "title": "プロキシ/SSL証明書の不一致（暗号化エラー）",
                "cause_text": "学内の通信を仲介するプロキシのSSL証明書が期限切れになっています。",
                "results": {
                    "ping": "✅ 正常\n応答は正常です。",
                    "traceroute": "✅ 正常\n目的地まで到達しています。",
                    "dns": "✅ 正常\n名前解決は正常です。",
                    "port": "✅ 正常\n通信の入り口自体は開いています。",
                    "session": "✅ 正常\nセッションの開始自体はできています。",
                    "cert": "❌ 異常\n証明書の有効期限が切れています。これが原因で通信全体がブロックされています。",
                    "server_load": "✅ 正常\nサーバー負荷に問題はありません。",
                },
            },
        },
    },
    "situation2": {
        "title": "🖥️ シチュエーション②：特定のWebアプリだけが時々重い、またはエラーになる",
        "description": (
            "多くのシステムは問題なく使えるのに、ある1つのWebアプリケーションだけが"
            "時々ひどく重くなったり、エラー画面が出たりします。原因を突き止めましょう。"
        ),
        "causes": {
            "L2": {
                "layer": "L2",
                "title": "スイッチの配線ループ（ブロードキャストストーム）",
                "cause_text": "誰かがLANケーブルを誤って輪っか状に接続してしまい、データが暴走しています。",
                "results": {
                    "ping": "⚠️ 異常\n該当サーバー周辺への応答が著しく遅く、パケットロスが多発しています。他の場所は正常です。",
                    "traceroute": "⚠️ 異常\n該当セグメント付近で遅延・パケットロスが発生しています。",
                    "dns": "⚠️ 一部異常\n名前解決自体はできますが、応答が普段より遅いです。",
                    "port": "⚠️ 不安定\n接続はできますが、途中で切れるなど不安定です。",
                    "session": "⚠️ 不安定\nセッションが度々切断されます。",
                    "cert": "✅ 正常\n証明書には問題ありません。",
                    "server_load": "✅ 正常\nサーバー自体のCPU・メモリは正常範囲です（ネットワーク側の問題）。",
                },
            },
            "L4": {
                "layer": "L4",
                "title": "ファイアウォールによるポートブロック",
                "cause_text": "ファイアウォールのルール設定ミスで、必要な通信ポートが塞がれています。",
                "results": {
                    "ping": "✅ 正常\nIPレベルの疎通（ping）は問題なく通ります。",
                    "traceroute": "✅ 正常\n目的のサーバーまで正常に到達しています。",
                    "dns": "✅ 正常\n名前解決も正常です。",
                    "port": "❌ 異常\n該当アプリの通信ポート（例：443番）への接続が拒否されています。",
                    "session": "❌ 確認不可\nポートが塞がれているため、セッションを開始できません。",
                    "cert": "❌ 確認不可\n接続自体ができないため、証明書を確認できません。",
                    "server_load": "❌ 確認不可\n通信が届かないため、サーバーの負荷を確認できません。",
                },
            },
            "L7_APP": {
                "layer": "L7",
                "title": "データベースのコネクション枯渇・メモリリーク",
                "cause_text": "アプリ自体の処理能力を超えるアクセスが集中し、データベース接続やメモリが限界に達しています。",
                "results": {
                    "ping": "✅ 正常\n応答は正常です。",
                    "traceroute": "✅ 正常\n目的地まで到達しています。",
                    "dns": "✅ 正常\n名前解決は正常です。",
                    "port": "✅ 正常\nポートは開いています。",
                    "session": "⚠️ 一部異常\nセッションは確立しますが、処理が返ってこないことがあります。",
                    "cert": "✅ 正常\n証明書には問題ありません。",
                    "server_load": "❌ 異常\nCPU・メモリ使用率が高騰し、データベース接続数が上限に達しています。",
                },
            },
            "L7_DNS": {
                "layer": "L7",
                "title": "DNSサーバーのダウン／レコード設定ミス",
                "cause_text": "DNSサーバーが停止しているか、ドメインのレコード設定に誤りがあります。",
                "results": {
                    "ping": "⚠️ 一部異常\nIPアドレスを直接指定すれば応答しますが、ドメイン名を指定すると失敗します。",
                    "traceroute": "⚠️ 一部異常\nドメイン名では経路確認自体が開始できません。",
                    "dns": "❌ 異常\n名前解決に失敗します。『ページが見つかりません』というエラーの原因です。",
                    "port": "❌ 確認不可\n名前解決ができないため、接続先が特定できません。",
                    "session": "❌ 確認不可\n接続先が特定できないため確認できません。",
                    "cert": "❌ 確認不可\n接続先が特定できないため確認できません。",
                    "server_load": "❌ 確認不可\n接続先が特定できないため確認できません。",
                },
            },
        },
    },
}

# ============================================================
# 診断ツール定義
# ============================================================
TOOLS = [
    {"key": "ping", "label": "📡 ping（ピン）で調べる", "hint": "おもに L1・L2・L3 の確認",
     "desc": "手元のパソコンから隣のルーター等までの基本的な疎通を確認します。"},
    {"key": "traceroute", "label": "🛣️ 経路（ルート）を見る", "hint": "おもに L3 の確認",
     "desc": "通過するルーターのホップ数を追跡します（traceroute相当）。"},
    {"key": "dns", "label": "🔎 サイトの名前を調べる（DNS）", "hint": "おもに L7 の確認",
     "desc": "ドメイン名からIPアドレスへの名前解決ができるか確認します（nslookup相当）。"},
    {"key": "port", "label": "🚪 ポートの開き具合を見る", "hint": "おもに L4 の確認",
     "desc": "アプリが使う通信の入り口が塞がれていないか確認します。"},
    {"key": "session", "label": "🔑 ログイン状態（セッション）を調べる", "hint": "おもに L5 の確認",
     "desc": "接続状態やログインセッションの維持状況を確認します。"},
    {"key": "cert", "label": "🔒 暗号化・証明書の状態を見る", "hint": "おもに L6 の確認",
     "desc": "通信の暗号化や証明書に不備がないかチェックします。"},
    {"key": "server_load", "label": "📊 サーバーの負荷（CPU/メモリ）を見る", "hint": "おもに L7 の確認",
     "desc": "サーバーの処理能力やDB接続状況を確認します（netstat/ss相当）。"},
]

ANSWER_CHOICES = [
    ("L1", "L1：物理層（ケーブル・電源など）"),
    ("L2", "L2：データリンク層（スイッチ配線など）"),
    ("L3", "L3：ネットワーク層（ルーティング設定など）"),
    ("L4", "L4：トランスポート層（ポート・ファイアウォールなど）"),
    ("L5", "L5：セッション層（ログイン・セッション管理など）"),
    ("L6", "L6：プレゼンテーション層（暗号化・証明書など）"),
    ("L7_APP", "L7：アプリケーション層（アプリ本体・DB負荷など）"),
    ("L7_DNS", "L7：DNS・名前解決の障害"),
]

# ============================================================
# セッション状態初期化
# ============================================================
def init_state():
    if "score" not in st.session_state:
        st.session_state.score = 0
    if "attempts" not in st.session_state:
        st.session_state.attempts = 0
    if "situation_key" not in st.session_state:
        new_problem()


def new_problem():
    situation_key = random.choice(list(SCENARIOS.keys()))
    cause_key = random.choice(list(SCENARIOS[situation_key]["causes"].keys()))
    st.session_state.situation_key = situation_key
    st.session_state.cause_key = cause_key
    st.session_state.history = []
    st.session_state.answered = False
    st.session_state.used_tools = set()
    st.session_state.last_animation = None


# ============================================================
# 表示系関数
# ============================================================
def render_diagram():
    """L1〜L7の全体像イラスト（HTML/CSSで描画）"""
    colors = {
        "L7": "#e74c3c", "L6": "#e67e22", "L5": "#f1c40f",
        "L4": "#2ecc71", "L3": "#1abc9c", "L2": "#3498db", "L1": "#9b59b6",
    }
    rows = ""
    for lk in LAYER_ORDER:
        name, desc = LAYER_INFO[lk]
        rows += f"""
        <div style="display:flex;align-items:center;margin:2px 0;">
            <div style="background:{colors[lk]};color:white;font-weight:bold;
                        width:60px;text-align:center;padding:6px 0;border-radius:6px 0 0 6px;">
                {lk}
            </div>
            <div style="background:#2c3e50;color:white;flex:1;padding:6px 10px;
                        border-radius:0 6px 6px 0;font-size:0.85em;">
                <b>{name}</b>　{desc}
            </div>
        </div>
        """
    st.markdown(
        f"""
        <div style="border:1px solid #444;padding:10px;border-radius:10px;background:#1e1e1e;">
        {rows}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_glossary():
    st.subheader("📖 用語辞典")
    for word, meaning in GLOSSARY.items():
        with st.expander(word):
            st.write(meaning)


def build_animation_html(tool_label, result_text, fault_layer, is_normal, border_color):
    """L1〜L7を通信が通過していくアニメーションHTMLを生成する。
    正常な場合はL7まで通過し、異常がある場合は該当レイヤーで停止して
    コマンド結果をアニメーション付きで表示する。
    """
    layers = ANIM_LAYER_ORDER
    stop_index = len(layers) - 1 if is_normal else layers.index(fault_layer)
    step_ms = 420

    layer_divs = ""
    for i, lk in enumerate(layers):
        name, _ = LAYER_INFO[lk]
        layer_divs += (
            f'<div class="layer" id="layer-{i}">'
            f'<span class="layer-code">{lk}</span>'
            f'<span class="layer-name">{name}</span>'
            f'</div>\n'
        )

    html = f"""
    <style>
      body {{ margin:0; font-family: "Helvetica Neue", Arial, sans-serif; }}
      .stack-wrap {{ display:flex; align-items:stretch; }}
      .track {{ position:relative; width:24px; }}
      .stack {{
          position:relative; flex:1; display:flex; flex-direction:column-reverse;
          gap:8px; padding:12px; background:#1e1e1e; border-radius:10px;
          border:1px solid #444; overflow:visible;
      }}
      .layer {{
          display:flex; align-items:center; gap:10px; background:#2c3e50; color:#bbb;
          padding:8px 12px; border-radius:6px; border:2px solid transparent;
          transition: border-color 0.3s ease, background 0.3s ease, color 0.3s ease;
      }}
      .layer.lit {{ border-color:#f1c40f; background:#3a3520; color:white; }}
      .layer.fault {{ border-color:#ff4d4d; background:#3a1f1f; color:white; animation: shake 0.4s; }}
      .layer.warn {{ border-color:#ffcc00; background:#3a3520; color:white; animation: shake 0.4s; }}
      .layer.success {{ border-color:#3ddc84; background:#1f3a2a; color:white; }}
      .layer-code {{ font-weight:bold; width:30px; text-align:center; font-size:0.9em; }}
      .layer-name {{ font-size:0.78em; color:#999; }}
      .packet {{
          position:absolute; left:-13px; width:18px; height:18px; border-radius:50%;
          background:#f1c40f; box-shadow:0 0 10px #f1c40f;
          transition: bottom 0.42s ease-in-out; bottom:8px;
      }}
      .packet.fault-packet {{ background:#ff4d4d; box-shadow:0 0 14px #ff4d4d; }}
      .packet.warn-packet {{ background:#ffcc00; box-shadow:0 0 14px #ffcc00; }}
      .packet.success-packet {{ background:#3ddc84; box-shadow:0 0 14px #3ddc84; }}
      @keyframes shake {{
          0%,100% {{ transform:translateX(0); }}
          25% {{ transform:translateX(-4px); }}
          75% {{ transform:translateX(4px); }}
      }}
      .result-panel {{ margin-top:12px; opacity:0; transition:opacity 0.5s ease; }}
      .result-panel.show {{ opacity:1; }}
      .result-box {{
          background:#111; font-family:monospace; padding:10px; border-radius:6px;
          white-space:pre-wrap; font-size:0.85em;
      }}
    </style>
    <div class="stack-wrap">
      <div class="track"><div class="packet" id="packet"></div></div>
      <div class="stack" id="stack">
        {layer_divs}
      </div>
    </div>
    <div class="result-panel" id="resultPanel"></div>
    <script>
      const stopIndex = {stop_index};
      const isNormal = {str(is_normal).lower()};
      const toolLabel = {json.dumps(tool_label)};
      const resultText = {json.dumps(result_text)};
      const borderColor = {json.dumps(border_color)};
      const layerEls = document.querySelectorAll('.layer');
      const stackEl = document.getElementById('stack');
      const packet = document.getElementById('packet');
      const resultPanel = document.getElementById('resultPanel');
      const total = layerEls.length;
      let i = 0;

      function positionPacket(idx) {{
          const el = layerEls[idx];
          const gap = 8, pad = 12, h = el.offsetHeight;
          const bottomPx = pad + idx * (h + gap) + h / 2 - 9;
          packet.style.bottom = bottomPx + 'px';
      }}

      function step() {{
          if (i > stopIndex) {{ finish(); return; }}
          layerEls[i].classList.add('lit');
          positionPacket(i);
          i++;
          setTimeout(step, {step_ms});
      }}

      function finish() {{
          const last = layerEls[stopIndex];
          last.classList.remove('lit');
          if (isNormal) {{
              last.classList.add('success');
              packet.classList.add('success-packet');
          }} else if (resultText.indexOf('⚠️') === 0) {{
              last.classList.add('warn');
              packet.classList.add('warn-packet');
          }} else {{
              last.classList.add('fault');
              packet.classList.add('fault-packet');
          }}
          const escaped = resultText.replace(/&/g,'&amp;').replace(/</g,'&lt;')
                                     .replace(/>/g,'&gt;').replace(/\\n/g,'<br>');
          resultPanel.innerHTML =
              '<div class="result-box" style="border:2px solid ' + borderColor +
              '; color:' + borderColor + ';">$ ' + toolLabel + '<br>' + escaped + '</div>';
          resultPanel.classList.add('show');
      }}

      setTimeout(function() {{ positionPacket(0); step(); }}, 100);
    </script>
    """
    return html


def classify_status(result_text):
    """結果テキストの先頭記号から状態を判定し、表示色を返す"""
    if result_text.startswith("❌"):
        return {"text_color": "#ff4d4d", "border_color": "#ff4d4d", "label": "異常"}
    if result_text.startswith("⚠️"):
        return {"text_color": "#ffcc00", "border_color": "#ffcc00", "label": "注意"}
    if result_text.startswith("✅"):
        return {"text_color": "#3ddc84", "border_color": "#3ddc84", "label": "正常"}
    return {"text_color": "#0f0", "border_color": "#333", "label": ""}


def render_history():
    if not st.session_state.history:
        st.info("まだ診断コマンドを実行していません。左のボタンを押して調査を始めましょう。")
        return
    st.markdown("#### 🖥️ 診断ログ")
    for entry in st.session_state.history:
        style = classify_status(entry["result"])
        st.markdown(
            f"""
            <div style="background:#111;color:{style['text_color']};font-family:monospace;
                        padding:10px;border-radius:6px;margin-bottom:8px;
                        white-space:pre-wrap;border:2px solid {style['border_color']};">
$ {entry['label']}
{entry['result']}
            </div>
            """,
            unsafe_allow_html=True,
        )


def get_current_cause():
    sit = SCENARIOS[st.session_state.situation_key]
    cause = sit["causes"][st.session_state.cause_key]
    return sit, cause


def run_tool(tool):
    sit, cause = get_current_cause()
    result_text = cause["results"][tool["key"]]
    st.session_state.history.append({"label": tool["label"], "result": result_text})
    st.session_state.used_tools.add(tool["key"])

    style = classify_status(result_text)
    is_normal = result_text.startswith("✅")
    st.session_state.last_animation = {
        "tool_label": tool["label"],
        "result_text": result_text,
        "fault_layer": cause["layer"],
        "is_normal": is_normal,
        "border_color": style["border_color"],
    }


def render_animation():
    st.markdown("#### 📡 通信アニメーション")
    anim = st.session_state.get("last_animation")
    if not anim:
        st.info("診断コマンドを押すと、通信がL1〜L7を通過していく様子がここに表示されます。")
        return
    html = build_animation_html(
        anim["tool_label"], anim["result_text"], anim["fault_layer"],
        anim["is_normal"], anim["border_color"],
    )
    components.html(html, height=560, scrolling=True)


def render_tools():
    st.markdown("#### 🧰 診断コマンド")
    cols = st.columns(2)
    for i, tool in enumerate(TOOLS):
        with cols[i % 2]:
            if st.button(tool["label"], key=f"tool_{tool['key']}", use_container_width=True,
                         disabled=st.session_state.answered):
                run_tool(tool)
            st.caption(f"{tool['hint']} — {tool['desc']}")


def render_answer_section():
    st.markdown("#### 🕵️ 診断結果：原因はどこ？")
    if st.session_state.answered:
        return
    labels = [c[1] for c in ANSWER_CHOICES]
    keys = [c[0] for c in ANSWER_CHOICES]
    choice_label = st.radio("障害の原因となっている層を選んでください：", labels, index=None)
    if st.button("✅ この答えで確定する", disabled=(choice_label is None)):
        chosen_key = keys[labels.index(choice_label)]
        st.session_state.attempts += 1
        sit, cause = get_current_cause()
        correct_key = st.session_state.cause_key
        st.session_state.answered = True
        st.session_state.last_correct = (chosen_key == correct_key)
        if st.session_state.last_correct:
            st.session_state.score += 1
        st.rerun()


def render_result_feedback():
    if not st.session_state.answered:
        return
    sit, cause = get_current_cause()
    layer = cause["layer"]
    name, _ = LAYER_INFO[layer]
    if st.session_state.last_correct:
        st.success(f"🎉 正解！ 原因は **{layer}（{name}）** — {cause['title']}")
    else:
        st.error(f"❌ 不正解。正しい原因は **{layer}（{name}）** — {cause['title']}")
    st.markdown(f"**解説：** {cause['cause_text']}")
    if st.button("➡️ 次の問題へ"):
        new_problem()
        st.rerun()


# ============================================================
# メイン画面
# ============================================================
def main():
    init_state()

    st.title("🛠️ ネットワーク障害診断シミュレーター")
    st.caption("OSI参照モデル（L1〜L7）の考え方で、障害の原因を切り分けよう！")

    with st.sidebar:
        st.metric("スコア", f"{st.session_state.score} / {st.session_state.attempts}")
        if st.button("🔄 新しい問題を出題", use_container_width=True):
            new_problem()
            st.rerun()
        st.divider()
        st.subheader("🗺️ OSI参照モデル 全体図")
        render_diagram()
        st.divider()
        render_glossary()

    sit, cause = get_current_cause()
    st.subheader(sit["title"])
    st.write(sit["description"])
    st.divider()

    col_left, col_right = st.columns([1, 1.2])
    with col_left:
        render_tools()
    with col_right:
        render_animation()

    with st.expander("📜 診断履歴（テキストログ）", expanded=False):
        render_history()

    st.divider()
    render_answer_section()
    render_result_feedback()


if __name__ == "__main__":
    main()