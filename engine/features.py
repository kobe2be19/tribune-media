"""Simplified views of the Substitution app features, drawn for the closing scene.

Keys match the log names in tribune-ops/reference/shipped-features.md. Each view only shows what
substitution.app describes for that feature. Keep each view to a few large parts so it reads
at a glance. Bars are schematic and carry no game numbers. Every part is drawn unframed.

Parts:
  ("chips", [labels], active_index)   at most 2 plain options; the active one is highlighted
  ("bars", [(label, fraction)])       at most 2
  ("rows", [(label, tag)])            at most 2
  ("button", label)                   an action word
  ("toggle", label, on)               shown as ON or OFF
  ("big", text)
  ("line",)                           schematic lead line
  ("court",)                          open court arcs with one tap point
  ("play",)                           schematic play diagram
  ("code",)                           four code dots
  ("note", text)
"""

FEATURES = {
    "Rotations": [("rows", [("ON COURT", "PLAYER 1"), ("UP NEXT", "PLAYER 6")])],
    "Playing time": [("bars", [("PLAYER 1", .85), ("PLAYER 2", .55)])],
    "Fatigue": [("bars", [("PLAYER 1", .9)]), ("button", "REST DUE")],
    "Fouls": [("bars", [("PLAYER 1", .6), ("PLAYER 2", .3)])],
    "Lineups": [("big", "+/-"), ("note", "EVERY FIVE USED")],
    "Scout card": [("chips", ["MAN", "ZONE"], 1), ("rows", [("THEIR SETS", "")])],
    "Rotation plan": [("chips", ["EQUAL", "BALANCED"], 1), ("bars", [("PLAYER 1", .7), ("PLAYER 2", .6)])],
    "Quick, Planned, and Practice": [("chips", ["QUICK"], -1), ("chips", ["PLANNED"], 0), ("chips", ["PRACTICE"], -1)],
    "Next-sub card": [("rows", [("IN", "PLAYER 6"), ("OUT", "PLAYER 1")]), ("button", "CONFIRM")],
    "Multi-player sub": [("rows", [("OUT 1", "IN 6"), ("OUT 2", "IN 7")]), ("button", "CONFIRM SUB")],
    "Floor views": [("chips", ["GAME", "MINUTES"], 1), ("bars", [("PLAYER 1", .7)])],
    "Call sheet": [("rows", [("PLAY 1", "BEST NOW")]), ("button", "CALL PLAY")],
    "Playbook": [("bars", [("PLAY 1", .85), ("PLAY 2", .55)]), ("note", "POINTS PER CALL")],
    "Final card": [("big", "FINAL"), ("note", "EVERYONE PLAYED")],
    "Minimum minutes": [("bars", [("PLAYER 1", .7)]), ("note", "MINIMUM MINUTES")],
    "Parent reports": [("bars", [("PLAYER 1", .7)]), ("button", "PARENT REPORTS")],
    "Game report": [("bars", [("PLAYER 1", .8), ("PLAYER 2", .6)]), ("note", "MINUTES VS TARGET")],
    "Season archive": [("rows", [("RECORD", ""), ("POINT DIFF", "")])],
    "Team share": [("rows", [("ROSTER", ""), ("PLAYBOOK", "")]), ("note", "ONE FILE")],
    "CSV export": [("big", "CSV"), ("note", "ANY GAME")],
    "Rotation templates": [("bars", [("TEMPLATE", .7)]), ("note", "USE AGAIN")],
    "Play export": [("play",), ("note", "EXPORT IMAGE")],
    "Advanced analytics": [("toggle", "ANALYTICS", False), ("note", "OFF FOR ESSENTIALS")],
    "Shot maps": [("court",), ("note", "TAP THE COURT")],
    "Live box score": [("line",), ("note", "LEAD CHART")],
    "Assistant on the bench": [("code",), ("toggle", "SCORE", True)],
    "Game clock": [("big", "Clock"), ("button", "PAUSE")],
    "League rules": [("chips", ["HIGH SCHOOL", "NBA"], 0), ("rows", [("PERIODS", "SET")])],
    "Offline courtside": [("rows", [("ROSTER", "SAVED"), ("PLAYBOOK", "SAVED")])],
}
