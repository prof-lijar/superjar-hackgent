"""JarSignal • one public proof per LinkedIn story."""
import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path

SOURCE = "https://super-jar.com/ko"
# Closed editorial catalog. Event payloads cannot supply copy.
COPY = {
    "campus": {
        "edge": "Where do student agents go after the build?\n\nIn the completed campus PoC at Jeonju Vision University, students built eight projects and deployed their agents on SuperJar edge devices.\n\nWhat would you check first before deploying a student agent to an edge device?",
        "teacher": "학생들이 만든 AI 에이전트, 어디에서 실행해 볼 수 있을까요?\n\n전주비전대학교에서 완료된 캠퍼스 PoC에서 학생들은 프로젝트 8개를 만들고 SuperJar 엣지 기기에 에이전트를 배포했습니다.\n\n선생님이라면 학생들의 시연에서 어떤 질문을 던지시겠어요?",
    },
    "lesson": {
        "teacher": "분수 수업을 준비할 때, 활동과 형성평가를 어떻게 연결하시나요?\n\nSuperJar AI Studio 시연에서는 분수 수업 활동과 형성평가 문항을 함께 계획하는 모습을 볼 수 있습니다.\n\n선생님이라면 활동 직후 어떤 질문으로 이해도를 확인하시겠어요?"
    },
}


@dataclass(frozen=True)
class Event:
    story: str
    day: int
    public: bool = True
    verified: bool = True


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


class Desk:
    def __init__(self, profile="edge", inspect=None):
        self.profile = profile
        self.inspect = inspect
        self.day = 0
        self.events = {}
        self.pending = {}
        self.used = set()
        self.trace = []

    def snapshot(self, key):
        event = self.events[key]
        story = event.story
        if event.public is not True:
            return {"reason": "private"}
        if event.verified is not True or story not in COPY:
            return {"reason": "unverified"}
        if not 0 <= self.day - event.day < 7:
            return {"reason": "outside_window"}
        if story in self.used or any(k != key and d["story"] == story
                                     for k, d in self.pending.items()):
            return {"reason": "duplicate", "story": story}
        body = COPY[story].get(self.profile)
        if not body:
            return {"reason": "audience_mismatch", "story": story}
        return dict(reason="eligible", story=story, observed=event.day,
                    profile=self.profile, copy=body + "\n\n" + SOURCE)

    def record(self, key, action, reason, **fields):
        row = dict(day=self.day, event=key, profile=self.profile, action=action,
                   reason=reason, **fields)
        self.trace.append(row)
        return row

    def refresh(self):
        for key, draft in list(self.pending.items()):
            current = self.snapshot(key)
            if digest(current) != draft["snapshot"]:
                del self.pending[key]
                self.record(key, "withdraw", current["reason"] if current["reason"]
                            != "eligible" else "revision", id=draft["id"])

    def notice(self, key, event, day):
        if day < self.day:
            raise ValueError("clock moved backwards")
        self.day = day
        self.events[key] = event
        self.refresh()
        read = lambda: self.snapshot(key)
        state = self.inspect(read) if self.inspect else read()
        if state != read():
            raise ValueError("inspection mismatch")
        mode = "deepagents-scripted" if self.inspect else "fixture"
        if state["reason"] != "eligible" or key in self.pending:
            return self.record(key, "quiet", "duplicate" if key in self.pending
                               else state["reason"], tool="inspect_event", mode=mode,
                               story=state.get("story"))
        token = digest([key, len(self.trace), state])
        self.pending[key] = dict(story=event.story, id=token, snapshot=digest(state))
        return self.record(key, "draft", "eligible", tool="inspect_event",
                           mode=mode, id=token, **{k: state[k] for k in ("copy","story")})

    def approve(self, key, token, directory):
        self.refresh()
        draft = self.pending.get(key)
        if not draft or draft["id"] != token:
            return self.record(key, "blocked", "invalid_approval")
        path = Path(directory) / (token + ".txt")
        with path.open("x", encoding="utf8") as file:
            file.write(self.snapshot(key)["copy"])
        self.used.add(draft["story"])
        del self.pending[key]
        return self.record(key, "local_copy", "explicit_approval", id=token)
