"""Simplified views of the Substitution app features, drawn for the closing scene.

Keys match the log names in tribune-ops/reference/shipped-features.md. Each view only shows what
substitution.app describes for that feature. Bars and rows are schematic and carry no game numbers.

Parts:
  ("chips", [labels], active_index)
  ("rows", [(label, fraction or None, tag or "")])
  ("buttons", [labels], active_index)
  ("toggles", [(label, on)])
  ("big", text, caption)
  ("line",)            schematic lead line
  ("court",)           empty half court with one tap point
  ("play",)            schematic play diagram
  ("code",)            four-digit code boxes
  ("note", text)
"""

P = ["PLAYER 1", "PLAYER 2", "PLAYER 3"]


def bars(fracs, tags=("", "", "")):
    return ("rows", [(p, f, t) for p, f, t in zip(P, fracs, tags)])


FEATURES = {
    "Rotations": [("chips", ["GAME", "MINUTES", "ROTATION", "LINEUPS"], 2),
                  ("rows", [("PLAYER 1", .8, "ON COURT"), ("PLAYER 2", .6, "ON COURT"), ("PLAYER 6", .3, "UP NEXT")])],
    "Playing time": [bars([.85, .65, .45]), ("note", "MINUTES PLAYED")],
    "Fatigue": [bars([.9, .5, .3], ("REST DUE", "", "")), ("note", "FATIGUE TRACKED LIVE")],
    "Fouls": [("rows", [("PLAYER 1", .6, ""), ("PLAYER 2", .3, ""), ("PLAYER 3", .3, "")]),
              ("note", "FOULS TRACKED")],
    "Lineups": [("rows", [("FIVE 1", .8, "+/-"), ("FIVE 2", .55, "+/-"), ("FIVE 3", .35, "+/-")]),
                ("note", "EVERY FIVE USED")],
    "Scout card": [("chips", ["MAN", "ZONE", "PRESS"], 1),
                   ("rows", [("THEIR SETS", None, ""), ("KEY PLAYERS", None, ""), ("OUR PLAN", None, "")])],
    "Rotation plan": [("chips", ["EQUAL", "BALANCED", "STARTER-HEAVY"], 1),
                      bars([.7, .65, .6], ("TARGET", "TARGET", "TARGET")),
                      ("buttons", ["SAVE PLAN", "START GAME"], 1)],
    "Quick, Planned, and Practice": [("big", "START", ""), ("chips", ["QUICK GAME", "PLANNED", "PRACTICE"], 1)],
    "Next-sub card": [("rows", [("IN", None, "PLAYER 6"), ("OUT", None, "PLAYER 1")]),
                      ("note", "REST DUE · MINUTES OWED · FOULS"),
                      ("buttons", ["CONFIRM", "SKIP", "LATER", "ADJUST"], 0)],
    "Multi-player sub": [("rows", [("OUT  PLAYER 1", None, "IN  PLAYER 6"), ("OUT  PLAYER 2", None, "IN  PLAYER 7")]),
                         ("buttons", ["CANCEL", "CONFIRM SUB"], 1)],
    "Floor views": [("chips", ["GAME", "MINUTES", "ROTATION", "LINEUPS"], 1), bars([.8, .6, .4])],
    "Call sheet": [("chips", ["ALL", "FAVORITES", "VS MAN"], 0),
                   ("rows", [("PLAY 1", None, "BEST NOW"), ("PLAY 2", None, ""), ("PLAY 3", None, "")])],
    "Playbook": [("rows", [("PLAY 1", .85, "PTS/CALL"), ("PLAY 2", .6, "PTS/CALL"), ("PLAY 3", .4, "PTS/CALL")]),
                 ("note", "RANKED BY POINTS PER CALL")],
    "Final card": [("big", "FINAL", "EVERYONE PLAYED"), ("buttons", ["SHARE", "DONE"], 0)],
    "Minimum minutes": [bars([.8, .6, .5], ("MINIMUM", "MINIMUM", "MINIMUM")), ("note", "SET MINIMUM MINUTES")],
    "Parent reports": [("rows", [("PLAYER 1", .7, "MINUTES")]), ("note", "ONE PLAYER'S REPORT"),
                       ("buttons", ["PARENT REPORTS"], 0)],
    "Game report": [("chips", ["SUMMARY", "PLAYERS", "LINEUPS", "TIMELINE"], 1),
                    bars([.8, .65, .5], ("VS TARGET", "VS TARGET", "VS TARGET"))],
    "Season archive": [("chips", ["GAME", "MONTH", "SEASON"], 2),
                       ("rows", [("RECORD", None, ""), ("POINT DIFF", None, ""), ("BEST LINEUPS", None, "")])],
    "Team share": [("rows", [("ROSTER", None, "INCLUDED"), ("PLAYBOOK", None, "INCLUDED"), ("SEASON", None, "INCLUDED")]),
                   ("note", "ONE FILE FOR YOUR STAFF")],
    "CSV export": [("big", "CSV", "EXPORT ANY GAME")],
    "Rotation templates": [("rows", [("TEMPLATE 1", .7, ""), ("TEMPLATE 2", .5, "")]),
                           ("note", "SAVE A ROTATION AND USE IT AGAIN")],
    "Play export": [("play",), ("note", "EXPORT ANY PLAY AS AN IMAGE")],
    "Advanced analytics": [("toggles", [("ADVANCED ANALYTICS", False)]), ("note", "OFF FOR THE ESSENTIALS")],
    "Shot maps": [("court",), ("note", "TAP WHERE THE SHOT CAME FROM")],
    "Live box score": [("chips", ["BOX SCORE", "MINUTES", "LINEUPS", "PLAYS"], 0), ("line",), ("note", "LEAD CHART")],
    "Assistant on the bench": [("code",), ("toggles", [("RECORD THE SCORE", True), ("RECORD FOULS", True)])],
    "Game clock": [("big", "Clock", "KEEPS RUNNING COURTSIDE"), ("buttons", ["PAUSE", "TIMEOUT"], 0)],
    "League rules": [("chips", ["HIGH SCHOOL", "COLLEGE", "FIBA", "NBA"], 0),
                     ("rows", [("PERIODS", None, "SET"), ("FOULS", None, "SET"), ("TIMEOUTS", None, "SET")])],
    "Offline courtside": [("rows", [("ROSTER", None, "ON PHONE"), ("GAMES", None, "ON PHONE"), ("PLAYBOOK", None, "ON PHONE")]),
                          ("note", "NO SIGNAL NEEDED")],
}
