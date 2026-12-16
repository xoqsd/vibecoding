from __future__ import annotations

import html
import math
import secrets
from typing import Any

import streamlit as st
import streamlit.components.v1 as components


MIN_PARTICIPANTS = 2
MAX_PARTICIPANTS = 100
WHEEL_COLORS = (
    "#f3a683",
    "#778beb",
    "#e77f67",
    "#63cdda",
    "#cf6a87",
    "#786fa6",
    "#f7d794",
    "#5965d8",
)
LADDER_COLORS = ("#e64c75", "#5965d8", "#13a89e", "#e09b2d", "#8c63d8", "#3283b8")


def random_index(count: int) -> int:
    """Return an unbiased random index in [0, count)."""
    return secrets.randbelow(count)


def default_ladder_results(count: int) -> list[str]:
    results = ["통과"] * count
    results[random_index(count)] = "꽝"
    return results


def reset_round() -> None:
    state = st.session_state
    state["winner_index"] = None
    state["wheel_rotation"] = 0.0
    state["animate_wheel"] = False
    state["wheel_fireworks"] = False
    state["ladder_rungs"] = None
    state["ladder_paths"] = None
    state["selected_ladder_index"] = None
    state["ladder_has_run"] = False
    state["animate_ladder"] = False
    state["ladder_fireworks"] = False
    state["ladder_error"] = ""


def initialize_state() -> None:
    state = st.session_state
    if "participant_count" not in state:
        state["participant_count"] = 4
    if "participant_names" not in state:
        state["participant_names"] = [""] * state["participant_count"]
    if "ladder_results" not in state:
        state["ladder_results"] = default_ladder_results(state["participant_count"])
    if "uses_default_results" not in state:
        state["uses_default_results"] = True
    if "draw_mode" not in state:
        state["draw_mode"] = "룰렛"

    defaults: dict[str, Any] = {
        "winner_index": None,
        "wheel_rotation": 0.0,
        "animate_wheel": False,
        "wheel_fireworks": False,
        "ladder_rungs": None,
        "ladder_paths": None,
        "selected_ladder_index": None,
        "ladder_has_run": False,
        "animate_ladder": False,
        "ladder_fireworks": False,
        "ladder_error": "",
    }
    for key, value in defaults.items():
        if key not in state:
            state[key] = value

    names = list(state["participant_names"])
    outcomes = list(state["ladder_results"][: len(names)])
    outcomes.extend(["통과"] * (len(names) - len(outcomes)))
    if state["uses_default_results"]:
        outcomes = [outcome or "통과" for outcome in outcomes]
        if "꽝" not in outcomes:
            outcomes[random_index(len(names))] = "꽝"
    state["participant_names"] = names
    state["ladder_results"] = outcomes
    state["participant_count"] = len(names)

    for index, name in enumerate(state["participant_names"]):
        name_key = f"participant_name_{index}"
        if name_key not in state:
            state[name_key] = name
    for index, outcome in enumerate(state["ladder_results"]):
        result_key = f"ladder_result_{index}"
        if state["uses_default_results"] or result_key not in state:
            state[result_key] = outcome


def resize_participants(count: int) -> None:
    state = st.session_state
    count = max(MIN_PARTICIPANTS, min(MAX_PARTICIPANTS, int(count)))
    names = list(state["participant_names"])
    outcomes = list(state["ladder_results"])
    previous_count = len(names)

    for index in range(min(previous_count, len(outcomes))):
        result_key = f"ladder_result_{index}"
        if result_key in state:
            outcomes[index] = state[result_key]

    if count > previous_count:
        names.extend([""] * (count - previous_count))
    elif count < previous_count:
        names = names[:count]
        for index in range(count, previous_count):
            state.pop(f"participant_name_{index}", None)
            state.pop(f"ladder_result_{index}", None)

    outcomes = outcomes[:count]
    outcomes.extend(["통과"] * (count - len(outcomes)))
    for index in range(previous_count, count):
        outcomes[index] = "통과"
        state[f"participant_name_{index}"] = ""

    if state["uses_default_results"]:
        outcomes = [outcome or "통과" for outcome in outcomes]
        if "꽝" not in outcomes:
            outcomes[random_index(count)] = "꽝"

    state["participant_names"] = names
    state["ladder_results"] = outcomes
    state["participant_count"] = count
    for index, outcome in enumerate(outcomes):
        result_key = f"ladder_result_{index}"
        if state["uses_default_results"] or index >= previous_count or result_key not in state:
            state[result_key] = outcome
    reset_round()


def count_changed() -> None:
    resize_participants(st.session_state["participant_count"])


def add_participant() -> None:
    resize_participants(st.session_state["participant_count"] + 1)


def remove_participant() -> None:
    resize_participants(st.session_state["participant_count"] - 1)


def name_changed(index: int) -> None:
    state = st.session_state
    state["participant_names"][index] = state[f"participant_name_{index}"]
    reset_round()


def outcome_changed(index: int) -> None:
    state = st.session_state
    state["ladder_results"][index] = state[f"ladder_result_{index}"]
    state["uses_default_results"] = False
    state["ladder_error"] = ""
    reset_round()


def mode_changed() -> None:
    state = st.session_state
    state["ladder_rungs"] = None
    state["ladder_paths"] = None
    state["selected_ladder_index"] = None
    state["ladder_has_run"] = False
    state["animate_ladder"] = False
    state["ladder_fireworks"] = False
    state["ladder_error"] = ""


def display_names() -> list[str]:
    return [
        name.strip() or f"참가자 {index + 1}"
        for index, name in enumerate(st.session_state["participant_names"])
    ]


def create_ladder_rungs(count: int) -> list[list[int]]:
    row_count = max(8, count * 2)
    rungs: list[list[int]] = []
    for _ in range(row_count):
        row: list[int] = []
        column = 0
        while column < count - 1:
            if random_index(100) < 32:
                row.append(column)
                column += 2
            else:
                column += 1
        rungs.append(row)

    if not any(rungs):
        rungs[random_index(row_count)].append(random_index(count - 1))
    return rungs


def ladder_path(
    start_column: int,
    rungs: list[list[int]],
    x_positions: list[float],
    top_y: float,
    bottom_y: float,
) -> tuple[list[tuple[float, float]], int]:
    column = start_column
    points = [(x_positions[column], top_y)]
    row_count = len(rungs)

    for row_index, row in enumerate(rungs):
        y = top_y + (bottom_y - top_y) * (row_index + 1) / (row_count + 1)
        points.append((x_positions[column], y))
        crossing = next((edge for edge in row if edge == column or edge + 1 == column), None)
        if crossing is not None:
            column = crossing + 1 if crossing == column else crossing
            points.append((x_positions[column], y))

    points.append((x_positions[column], bottom_y))
    return points, column


def svg_path(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    commands = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    commands.extend(f"L {x:.2f} {y:.2f}" for x, y in points[1:])
    return " ".join(commands)


def path_length(points: list[tuple[float, float]]) -> float:
    return sum(
        math.hypot(x2 - x1, y2 - y1)
        for (x1, y1), (x2, y2) in zip(points, points[1:])
    )


def fireworks_markup(start_delay: float = 0.0) -> str:
    particles: list[str] = []
    colors = ("#ff4757", "#ffa502", "#2ed573", "#1e90ff", "#a55eea", "#ff6b81", "#ffd32a")
    for burst in range(3):
        origin_x = (20, 50, 80)[burst]
        origin_y = 45
        for index in range(20):
            angle = math.tau * index / 20
            distance = 55 + random_index(66)
            dx = math.cos(angle) * distance
            dy = math.sin(angle) * distance
            color = colors[random_index(len(colors))]
            delay = start_delay + burst * 0.12
            particles.append(
                f'<i style="left:{origin_x}%;top:{origin_y}%;--dx:{dx:.1f}px;'
                f'--dy:{dy:.1f}px;--color:{color};animation-delay:{delay:.2f}s"></i>'
            )
    return f'<div class="fireworks" aria-hidden="true">{"".join(particles)}</div>'


def wheel_html(
    entries: list[str],
    winner_index: int | None,
    rotation: float,
    animate: bool,
    fireworks: bool,
) -> str:
    width, height = 460, 490
    center_x, center_y, radius = 230, 245, 207
    slice_angle = math.tau / len(entries)
    sectors: list[str] = []
    labels: list[str] = []
    winner_sector = ""
    winner_label = ""
    for index, name in enumerate(entries):
        start = -math.pi / 2 + index * slice_angle
        end = start + slice_angle
        start_x = center_x + radius * math.cos(start)
        start_y = center_y + radius * math.sin(start)
        end_x = center_x + radius * math.cos(end)
        end_y = center_y + radius * math.sin(end)
        large_arc = 1 if slice_angle > math.pi else 0
        selected = index == winner_index
        path_data = (
            f"M {center_x} {center_y} L {start_x:.2f} {start_y:.2f} "
            f"A {radius} {radius} 0 {large_arc} 1 {end_x:.2f} {end_y:.2f} Z"
        )
        color = WHEEL_COLORS[index % len(WHEEL_COLORS)]
        if selected:
            middle = start + slice_angle / 2
            offset_x = math.cos(middle) * 10
            offset_y = math.sin(middle) * 10
            group_transform = (
                f'transform="translate({offset_x:.2f} {offset_y:.2f}) '
                f'translate({center_x} {center_y}) scale(1.075) '
                f'translate(-{center_x} -{center_y})"'
            )
            group_class = ""
            group_style = ""
            if animate:
                group_class = 'class="winner-sector-group expanding"'
                group_style = (
                    f'style="--offset-x:{offset_x:.2f}px;--offset-y:{offset_y:.2f}px"'
                )
                group_transform = 'transform="translate(0 0)"'
            else:
                group_class = 'class="winner-sector-group"'
                group_style = (
                    f'style="--offset-x:{offset_x:.2f}px;--offset-y:{offset_y:.2f}px"'
                )
            winner_sector = (
                f"<g {group_class} {group_style} {group_transform}>"
                f'<path d="{path_data}" fill="{color}" stroke="#fff" stroke-width="3"/>'
                f'<path class="winner-shine" d="{path_data}" fill="#fff"/>'
                "</g>"
            )
        else:
            sectors.append(
                f'<path d="{path_data}" fill="{color}" stroke="#fff" stroke-width="2"/>'
            )

        middle = start + slice_angle / 2
        text_x = center_x + radius * 0.67 * math.cos(middle)
        text_y = center_y + radius * 0.67 * math.sin(middle)
        label = name if len(name) <= 12 else f"{name[:11]}…"
        text_rotation = math.degrees(middle + math.pi / 2)
        font_size = max(8, min(18, (2 * math.pi * radius / len(entries)) * 0.55))
        label_markup = (
            f'<text x="{text_x:.2f}" y="{text_y:.2f}" '
            f'transform="rotate({text_rotation:.2f} {text_x:.2f} {text_y:.2f})" '
            f'text-anchor="middle" dominant-baseline="middle" fill="#fff" '
            f'font-size="{font_size:.1f}" font-weight="700">{html.escape(label)}</text>'
        )
        if selected:
            winner_label = label_markup
        else:
            labels.append(label_markup)

    if winner_sector:
        winner_sector = winner_sector.replace(
            "</g>",
            f"{winner_label}</g>",
        )

    if animate and winner_index is not None:
        wheel_transform = (
            f'<g class="wheel" style="--final-rotation:{rotation:.2f}deg">'
        )
    else:
        wheel_transform = (
            f'<g transform="rotate({rotation:.2f} {center_x} {center_y})">'
        )

    celebration = fireworks_markup(5.2) if fireworks else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: sans-serif; overflow: hidden; }}
  .frame {{ position: relative; width: {width}px; max-width: 100%; height: {height}px; margin: auto; }}
  svg {{ display: block; width: 100%; height: auto; overflow: visible; }}
  .pointer {{ fill: #24294b; }}
  @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(var(--final-rotation)); }} }}
  .wheel {{ transform-box: view-box; transform-origin: 50% 50%; animation: spin 5.2s cubic-bezier(.12,.75,.2,1) forwards; }}
  .winner-sector-group {{ transform-box: view-box; transform-origin: 50% 50%; }}
  .winner-sector-group.expanding {{ animation: winner-expand 750ms cubic-bezier(.2,.8,.2,1) 5.2s forwards; }}
  @keyframes winner-expand {{ to {{ transform: translate(var(--offset-x),var(--offset-y)) scale(1.075); }} }}
  .winner-shine {{ opacity: 0; animation: winner-pulse 1.8s ease-in-out infinite; }}
  .winner-sector-group.expanding .winner-shine {{ animation-delay: 5.95s; }}
  @keyframes winner-pulse {{ 0%,100% {{ opacity: 0; }} 50% {{ opacity: .88; }} }}
  .fireworks {{ position: absolute; inset: 20px 0; overflow: hidden; pointer-events: none; }}
  .fireworks i {{ position: absolute; width: 8px; height: 8px; border-radius: 2px; background: var(--color); box-shadow: 0 0 8px var(--color); animation: burst 1.35s cubic-bezier(.15,.55,.35,1) forwards; }}
  @keyframes burst {{ 0% {{ opacity: 0; transform: translate(0,0) scale(.3); }} 12% {{ opacity: 1; }} 100% {{ opacity: 0; transform: translate(var(--dx),var(--dy)) scale(.05) rotate(180deg); }} }}
  @keyframes winner-pop {{ 0% {{ opacity: 0; transform: scale(.65) translateY(8px); }} 70% {{ transform: scale(1.12); }} 100% {{ opacity: 1; transform: scale(1) translateY(0); }} }}
  @media (prefers-reduced-motion: reduce) {{ .wheel,.winner-sector-group.expanding {{ animation-duration: .01ms; }} .winner-shine {{ animation: none; }} .fireworks i {{ animation-duration: .01ms; }} }}
</style>
</head>
<body>
<div class="frame">
  <svg viewBox="0 0 {width} {height}" role="img" aria-label="참가자 룰렛">
    <path class="pointer" d="M 211 9 L 249 9 L 230 40 Z"/>
    {wheel_transform}
      {"".join(sectors)}
      {winner_sector}
      {"".join(labels)}
      <circle cx="{center_x}" cy="{center_y}" r="11" fill="#fff"/>
    </g>
  </svg>
  {celebration}
</div>
</body>
</html>"""


def ladder_html(
    names: list[str],
    outcomes: list[str],
    rungs: list[list[int]],
    paths: list[tuple[list[tuple[float, float]], int]] | None,
    selected_index: int | None,
    animate: bool,
    fireworks: bool,
) -> str:
    width = max(720, (len(names) - 1) * 110 + 120)
    height = 440
    top_y, bottom_y, margin_x = 62.0, height - 58.0, 60.0
    spacing = (width - margin_x * 2) / (len(names) - 1)
    x_positions = [margin_x + spacing * index for index in range(len(names))]
    row_count = len(rungs)

    svg_parts = [
        f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        'role="img" aria-label="사다리 경로">',
        '<g fill="none" stroke="#c8cede" stroke-width="2">',
    ]
    for x in x_positions:
        svg_parts.append(f'<path d="M {x:.2f} {top_y} V {bottom_y}"/>')
    svg_parts.append('</g><g fill="none" stroke="#aeb7cd" stroke-width="3" stroke-linecap="round">')
    for row_index, row in enumerate(rungs):
        y = top_y + (bottom_y - top_y) * (row_index + 1) / (row_count + 1)
        for column in row:
            svg_parts.append(
                f'<path d="M {x_positions[column]:.2f} {y:.2f} '
                f'H {x_positions[column + 1]:.2f}"/>'
            )
    svg_parts.append("</g>")

    if paths is not None:
        for index, (points, _) in enumerate(paths):
            length = path_length(points)
            dash = (
                f'stroke-dasharray="{length:.1f}" stroke-dashoffset="{length:.1f}" '
                'class="drawing"'
                if animate
                else ""
            )
            delay = f"animation-delay:{index * 0.04:.2f}s" if animate else ""
            svg_parts.append(
                f'<path d="{svg_path(points)}" fill="none" '
                f'stroke="{LADDER_COLORS[index % len(LADDER_COLORS)]}" '
                f'stroke-width="3" stroke-linecap="round" stroke-linejoin="round" '
                f'{dash} style="{delay}"/>'
            )

    if selected_index is not None:
        points, _ = ladder_path(selected_index, rungs, x_positions, top_y, bottom_y)
        length = path_length(points)
        if animate:
            selected_class = "selected drawing"
            selected_style = (
                f"stroke-dasharray:{length:.1f};stroke-dashoffset:{length:.1f};"
                "animation-delay:3s,3s"
            )
        else:
            selected_class = "selected"
            selected_style = ""
        svg_parts.append(
            f'<path d="{svg_path(points)}" fill="none" class="{selected_class}" '
            'stroke="#e64c75" '
            f'stroke-width="6" stroke-linecap="round" stroke-linejoin="round" '
            f'style="{selected_style}"/>'
        )

    for index, name in enumerate(names):
        x = x_positions[index]
        safe_name = html.escape(name if len(name) <= 18 else f"{name[:17]}…")
        safe_outcome = html.escape(outcomes[index] if outcomes[index].strip() else f"결과 {index + 1}")
        is_selected = index == selected_index
        svg_parts.append(
            f'<rect x="{x - spacing * .43:.2f}" y="12" width="{spacing * .86:.2f}" '
            f'height="28" rx="8" fill="{"#fff0f3" if is_selected else "transparent"}"/>'
        )
        svg_parts.append(
            f'<text x="{x:.2f}" y="26" text-anchor="middle" dominant-baseline="middle" '
            f'fill="{"#c52b51" if is_selected else "#303650"}" '
            f'font-size="14" font-weight="600">{safe_name}</text>'
        )
        svg_parts.append(
            f'<text x="{x:.2f}" y="{height - 24}" text-anchor="middle" '
            f'dominant-baseline="middle" fill="#303650" font-size="14">'
            f'{safe_outcome}</text>'
        )
    svg_parts.append("</svg>")

    celebration = fireworks_markup(3.0) if fireworks else ""
    svg_markup = "".join(svg_parts)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: sans-serif; overflow: hidden; }}
  .scroll {{ width: 100%; height: {height}px; overflow-x: auto; overflow-y: hidden; position: relative; }}
  svg {{ display: block; max-width: none; }}
  .drawing {{ animation: draw-path 3s ease-out forwards; }}
  .selected {{ stroke: #e64c75; animation: pulse-color 1.5s ease-in-out infinite; }}
  .selected.drawing {{ animation: draw-path 3s ease-out forwards, pulse-color 1.5s ease-in-out 3s infinite; }}
  @keyframes draw-path {{ to {{ stroke-dashoffset: 0; }} }}
  @keyframes pulse-color {{ 0%,100% {{ stroke: #e64c75; }} 50% {{ stroke: #f8dbe2; }} }}
  .fireworks {{ position: absolute; inset: 10px 0; overflow: hidden; pointer-events: none; }}
  .fireworks i {{ position: absolute; width: 8px; height: 8px; border-radius: 2px; background: var(--color); box-shadow: 0 0 8px var(--color); animation: burst 1.35s cubic-bezier(.15,.55,.35,1) forwards; }}
  @keyframes burst {{ 0% {{ opacity: 0; transform: translate(0,0) scale(.3); }} 12% {{ opacity: 1; }} 100% {{ opacity: 0; transform: translate(var(--dx),var(--dy)) scale(.05) rotate(180deg); }} }}
  @media (prefers-reduced-motion: reduce) {{ .drawing {{ animation-duration: .01ms; }} .selected {{ animation: none; }} .fireworks i {{ animation-duration: .01ms; }} }}
</style>
</head>
<body>
<div class="scroll">{svg_markup}{celebration}</div>
</body>
</html>"""


def select_ladder_participant(index: int) -> None:
    state = st.session_state
    if state["ladder_rungs"] is None:
        state["ladder_rungs"] = create_ladder_rungs(len(state["participant_names"]))
    state["selected_ladder_index"] = index


def run_ladder() -> None:
    state = st.session_state
    outcomes = [item.strip() for item in state["ladder_results"]]
    if any(not item for item in outcomes):
        state["ladder_error"] = "사다리 결과를 모두 입력해 주세요."
        return

    if state["ladder_has_run"] or state["ladder_rungs"] is None:
        state["ladder_rungs"] = create_ladder_rungs(len(state["participant_names"]))
    rungs = state["ladder_rungs"]
    names = display_names()
    width = max(720, (len(names) - 1) * 110 + 120)
    spacing = (width - 120) / (len(names) - 1)
    x_positions = [60 + spacing * index for index in range(len(names))]
    state["ladder_paths"] = [
        ladder_path(index, rungs, x_positions, 62.0, 382.0)
        for index in range(len(names))
    ]
    state["selected_ladder_index"] = None
    state["ladder_has_run"] = True
    state["ladder_error"] = ""
    state["animate_ladder"] = True
    state["ladder_fireworks"] = True


def spin_wheel() -> None:
    state = st.session_state
    index = random_index(len(state["participant_names"]))
    slice_angle = 360 / len(state["participant_names"])
    alignment = (360 - (index + 0.5) * slice_angle) % 360
    turns = 5 + random_index(3)
    state["winner_index"] = index
    state["wheel_rotation"] = turns * 360 + alignment
    state["animate_wheel"] = True
    state["wheel_fireworks"] = True


def render_name_inputs() -> None:
    names = st.session_state["participant_names"]
    for start in range(0, len(names), 2):
        columns = st.columns(2)
        for offset, column in enumerate(columns):
            index = start + offset
            if index >= len(names):
                continue
            with column:
                st.text_input(
                    f"참가자 {index + 1}",
                    key=f"participant_name_{index}",
                    max_chars=30,
                    placeholder=f"참가자 {index + 1}",
                    on_change=name_changed,
                    args=(index,),
                )


def render_outcome_inputs() -> None:
    outcomes = st.session_state["ladder_results"]
    for start in range(0, len(outcomes), 2):
        columns = st.columns(2)
        for offset, column in enumerate(columns):
            index = start + offset
            if index >= len(outcomes):
                continue
            with column:
                st.text_input(
                    f"결과 {index + 1}",
                    key=f"ladder_result_{index}",
                    max_chars=60,
                    placeholder=f"결과 {index + 1} 입력",
                    on_change=outcome_changed,
                    args=(index,),
                )


def main() -> None:
    st.set_page_config(page_title="룰렛·사다리 뽑기", page_icon="🎯", layout="wide")
    initialize_state()
    is_ladder = st.session_state["draw_mode"] == "사다리타기"
    app_width = "1280px" if is_ladder else "980px"
    st.markdown(
        f"""
        <style>
          .stApp {{ background: #f4f6fb; color: #20233a; }}
          .block-container {{ max-width: {app_width}; padding: 32px 16px 3rem; }}
          h1 {{ margin: 0 0 8px; text-align: center; font-size: clamp(1.7rem, 5vw, 2.4rem); }}
          .subtitle {{ text-align: center; color: #666b80; margin: 0 0 24px; }}
          div[data-testid="stVerticalBlockBorderWrapper"] {{
            border: 1px solid #e4e7f0 !important;
            border-radius: 20px !important;
            background: #fff !important;
            box-shadow: 0 8px 28px rgb(34 42 79 / 6%);
          }}
          div[data-testid="stVerticalBlockBorderWrapper"] > div {{ padding: 24px !important; }}
          .panel-heading {{ margin: 0 0 16px; font-size: 1.15rem; font-weight: 700; }}
          .count-label {{ padding-top: 10px; font-weight: 700; }}
          div[data-testid="stTextInput"] label,
          div[data-testid="stNumberInput"] label {{ color: #666b80; font-size: .88rem; font-weight: 700; }}
          input {{ border-radius: 10px !important; }}
          div[data-testid="stButton"] > button {{
            min-height: 42px;
            border-radius: 10px;
            font-weight: 700;
            transition: transform 120ms ease, background 120ms ease;
          }}
          div[data-testid="stButton"] > button:active {{ transform: translateY(1px); }}
          button[data-testid="stBaseButton-primary"] {{
            color: #fff !important;
            border-color: #5965d8 !important;
            background: #5965d8 !important;
          }}
          button[data-testid="stBaseButton-primary"]:hover {{
            border-color: #4854c5 !important;
            background: #4854c5 !important;
          }}
          button[data-testid="stBaseButton-secondary"] {{
            color: #303b83 !important;
            border-color: transparent !important;
            background: #eef0ff !important;
          }}
          button[data-testid="stBaseButton-secondary"]:hover {{ background: #e1e5ff !important; }}
          div[data-testid="stRadio"] > label {{ display: none; }}
          div[data-testid="stRadio"] div[role="radiogroup"] {{
            display: flex;
            gap: 8px;
            margin-bottom: 18px;
            padding: 5px;
            border-radius: 12px;
            background: #f1f2f8;
          }}
          div[data-testid="stRadio"] div[role="radiogroup"] label {{
            flex: 1;
            justify-content: center;
            margin: 0;
            padding: 9px 12px;
            border-radius: 9px;
            color: #555b76;
            background: transparent;
            font-weight: 700;
          }}
          div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {{
            color: #303b83;
            background: #fff;
            box-shadow: 0 2px 8px rgb(34 42 79 / 10%);
          }}
          div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {{ display: none; }}
          .result-caption {{ margin: 16px 0 4px; color: #424a70; font-size: 1.1rem; font-weight: 700; }}
          .winner-name {{
            min-height: 2.8rem;
            color: #e64c75;
            font-size: clamp(1.7rem, 6vw, 2.5rem);
            font-weight: 800;
            line-height: 1.15;
            text-align: center;
          }}
          .winner-result-pop {{ animation: winner-pop 500ms cubic-bezier(.2,.8,.2,1) 5.2s both; }}
          .ladder-hint {{ margin: 0 0 12px; color: #666b80; font-size: .88rem; text-align: center; }}
          .ladder-results-heading {{ margin: 20px 0 12px; padding-top: 16px; border-top: 1px solid #e8eaf2; }}
          .ladder-results-heading strong {{ font-size: 1rem; }}
          .ladder-results-heading p {{ margin: 6px 0 0; color: #666b80; font-size: .9rem; }}
          @keyframes winner-pop {{
            0% {{ opacity: 0; transform: scale(.65) translateY(8px); }}
            70% {{ transform: scale(1.12); }}
            100% {{ opacity: 1; transform: scale(1) translateY(0); }}
          }}
          @media (max-width: 720px) {{
            .block-container {{ padding: 24px 12px 2rem; }}
            div[data-testid="stVerticalBlockBorderWrapper"] > div {{ padding: 18px !important; }}
            .block-container > div[data-testid="stVerticalBlock"] > div[data-testid="stHorizontalBlock"] {{
              flex-direction: column !important;
            }}
          }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("룰렛·사다리 뽑기")
    st.markdown(
        '<p class="subtitle">참가자와 결과를 설정하고 원하는 방식으로 뽑아보세요.</p>',
        unsafe_allow_html=True,
    )

    settings_column, game_column = st.columns(
        (0.65, 1.35) if is_ladder else (0.95, 1.05),
        gap="large",
    )

    with settings_column:
        with st.container(border=True):
            st.markdown('<div class="panel-heading">참가자 설정</div>', unsafe_allow_html=True)
            count_column, number_column, add_column, remove_column = st.columns(
                (1.2, 0.9, 0.8, 0.8), gap="small"
            )
            with count_column:
                st.markdown('<div class="count-label">참가자 수</div>', unsafe_allow_html=True)
            with number_column:
                st.number_input(
                    "참가자 수",
                    min_value=MIN_PARTICIPANTS,
                    max_value=MAX_PARTICIPANTS,
                    step=1,
                    key="participant_count",
                    on_change=count_changed,
                    label_visibility="collapsed",
                )
            with add_column:
                st.button(
                    "＋ 추가",
                    on_click=add_participant,
                    disabled=st.session_state["participant_count"] >= MAX_PARTICIPANTS,
                    use_container_width=True,
                )
            with remove_column:
                st.button(
                    "－ 감소",
                    on_click=remove_participant,
                    disabled=st.session_state["participant_count"] <= MIN_PARTICIPANTS,
                    use_container_width=True,
                )
            render_name_inputs()

            if is_ladder:
                st.markdown(
                    '<div class="ladder-results-heading"><strong>사다리 결과 입력</strong>'
                    '<p>각 참가자 칸에 도착할 결과를 하나씩 입력하세요.</p></div>',
                    unsafe_allow_html=True,
                )
                render_outcome_inputs()

    with game_column:
        with st.container(border=True):
            st.radio(
                "뽑기 방식",
                ("룰렛", "사다리타기"),
                horizontal=True,
                key="draw_mode",
                on_change=mode_changed,
                label_visibility="collapsed",
            )

            if not is_ladder:
                animate = st.session_state["animate_wheel"]
                fireworks = st.session_state["wheel_fireworks"]
                rotation = st.session_state["wheel_rotation"]
                winner_index = st.session_state["winner_index"]
                st.session_state["animate_wheel"] = False
                st.session_state["wheel_fireworks"] = False
                components.html(
                    wheel_html(
                        display_names(),
                        winner_index,
                        rotation,
                        animate,
                        fireworks,
                    ),
                    height=500,
                    scrolling=False,
                )
                st.button(
                    "룰렛 돌리기",
                    type="primary",
                    on_click=spin_wheel,
                    use_container_width=True,
                )
                if winner_index is not None:
                    animation_class = "winner-result-pop" if animate else ""
                    st.markdown(
                        '<p class="result-caption">당첨 결과:</p>'
                        f'<div class="winner-name {animation_class}">'
                        f'{html.escape(display_names()[winner_index])}</div>',
                        unsafe_allow_html=True,
                    )
            else:
                names = display_names()
                st.markdown(
                    '<p class="ladder-hint">참가자 이름 버튼을 누르면 해당 경로가 강조됩니다.</p>',
                    unsafe_allow_html=True,
                )
                for start in range(0, len(names), 4):
                    columns = st.columns(min(4, len(names) - start))
                    for offset, column in enumerate(columns):
                        index = start + offset
                        with column:
                            st.button(
                                names[index],
                                key=f"select_ladder_{index}",
                                type=(
                                    "primary"
                                    if st.session_state["selected_ladder_index"] == index
                                    else "secondary"
                                ),
                                on_click=select_ladder_participant,
                                args=(index,),
                                use_container_width=True,
                            )

                animate = st.session_state["animate_ladder"]
                fireworks = st.session_state["ladder_fireworks"]
                st.session_state["animate_ladder"] = False
                st.session_state["ladder_fireworks"] = False
                components.html(
                    ladder_html(
                        names,
                        st.session_state["ladder_results"],
                        st.session_state["ladder_rungs"] or [],
                        st.session_state["ladder_paths"],
                        st.session_state["selected_ladder_index"],
                        animate,
                        fireworks,
                    ),
                    height=470,
                    scrolling=True,
                )
                st.button(
                    "다시하기" if st.session_state["ladder_has_run"] else "사다리 타기",
                    type="primary",
                    on_click=run_ladder,
                    use_container_width=True,
                )
                if st.session_state["ladder_error"]:
                    st.error(st.session_state["ladder_error"])
                if st.session_state["ladder_has_run"] and st.session_state["ladder_paths"]:
                    st.markdown(
                        '<p class="result-caption">사다리 결과:</p>',
                        unsafe_allow_html=True,
                    )
                    for index, (_, destination) in enumerate(st.session_state["ladder_paths"]):
                        st.write(
                            f"{names[index]} → "
                            f"{st.session_state['ladder_results'][destination].strip()}"
                        )


if __name__ == "__main__":
    main()
