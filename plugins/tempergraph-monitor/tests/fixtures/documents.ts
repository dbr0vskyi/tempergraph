// Written by make_fixtures.py; do not edit. The same documents as the .json files beside it.

export const status = {
  "schema_version": 1,
  "generated_at": "2026-12-15T21:45:59.621Z",
  "threads": [
    {
      "thread_id": "demo/T-1",
      "workflow": "demo",
      "state": "paused",
      "alive": false,
      "pending_gates": [
        {
          "unit": "review",
          "item": null,
          "kind": "escalation",
          "resume": "tempergraph resume demo T-1 --decision <proceed|retry|back:draft|stop> --reason <engine_defect|judge_error|environment|plan|request|other>"
        }
      ],
      "log_path": "/work/repo/.tempergraph/runs/demo/T-1/run.jsonl",
      "cost": {
        "reported": 0.1,
        "incomplete": false,
        "completeness": "complete",
        "counters": {
          "reported": 0.09999999999999999,
          "estimated": 0.0,
          "estimated_only": 0.0,
          "sessions": 10,
          "reported_sessions": 10,
          "estimated_sessions": 0,
          "unmeasured": 0
        }
      },
      "executors": {
        "claude": "standin"
      },
      "settings_digest": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
      "overridden_keys": [],
      "settings_stale": false,
      "workspace": {
        "mode": "worktree",
        "path": "/work/repo.worktrees/demo--T-1",
        "branch": "tg/demo/T-1",
        "state": "active"
      },
      "exit_code": 3,
      "exit_reason": "escalation",
      "engine": "0.12.1",
      "engine_digest": "5bb87d8bd726",
      "program": "/work/repo/plugins/tempergraph-monitor/tests/fixtures/make_fixtures.py",
      "workflow_version": "0.1.0",
      "registered_version": null
    }
  ]
} as const

export const detailPaused = {
  "schema_version": 1,
  "generated_at": "2026-12-15T21:45:59.641Z",
  "run": {
    "thread_id": "demo/T-1",
    "workflow": "demo",
    "state": "paused",
    "alive": false,
    "pending_gates": [
      {
        "unit": "review",
        "item": null,
        "kind": "escalation",
        "resume": "tempergraph resume demo T-1 --decision <proceed|retry|back:draft|stop> --reason <engine_defect|judge_error|environment|plan|request|other>"
      }
    ],
    "log_path": "/work/repo/.tempergraph/runs/demo/T-1/run.jsonl",
    "cost": {
      "reported": 0.1,
      "incomplete": false,
      "completeness": "complete",
      "counters": {
        "reported": 0.09999999999999999,
        "estimated": 0.0,
        "estimated_only": 0.0,
        "sessions": 10,
        "reported_sessions": 10,
        "estimated_sessions": 0,
        "unmeasured": 0
      }
    },
    "executors": {
      "claude": "standin"
    },
    "settings_digest": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    "overridden_keys": [],
    "settings_stale": false,
    "workspace": {
      "mode": "worktree",
      "path": "/work/repo.worktrees/demo--T-1",
      "branch": "tg/demo/T-1",
      "state": "active"
    },
    "exit_code": 3,
    "exit_reason": "escalation",
    "engine": "0.12.1",
    "engine_digest": "5bb87d8bd726",
    "program": "/work/repo/plugins/tempergraph-monitor/tests/fixtures/make_fixtures.py",
    "workflow_version": "0.1.0",
    "registered_version": null,
    "segment": 0,
    "last_seq": 59,
    "run_dir": "/work/repo/.tempergraph/runs/demo/T-1",
    "plan_digest": "e05012381a54c0f78b60456991b3ee095760fcbdd0f96a11dbc8ee789c93afc3",
    "continue_with": "tempergraph run demo <request> --continues demo/T-1 --left-out <label>=<reason> --reason <engine_defect|judge_error|environment|plan|request|other>"
  },
  "plan": [
    {
      "name": "draft",
      "kind": "step",
      "gated": true,
      "executor": "claude",
      "judge_executor": "claude",
      "alias": null,
      "edges": [
        {
          "target": "review",
          "on": "PROCEED"
        },
        {
          "target": "human",
          "on": "ESCALATE"
        },
        {
          "target": "end",
          "on": "STOP"
        }
      ],
      "items": null
    },
    {
      "name": "review",
      "kind": "step",
      "gated": true,
      "executor": "claude",
      "judge_executor": "claude",
      "alias": null,
      "edges": [
        {
          "target": "finalizer",
          "on": "PROCEED"
        },
        {
          "target": "draft",
          "on": "BACK"
        },
        {
          "target": "human",
          "on": "ESCALATE"
        },
        {
          "target": "end",
          "on": "STOP"
        }
      ],
      "items": null
    },
    {
      "name": "finalizer",
      "kind": "finalizer",
      "gated": false,
      "executor": null,
      "judge_executor": null,
      "alias": null,
      "edges": [],
      "items": null
    }
  ],
  "plan_stale": false,
  "units": [
    {
      "name": "draft",
      "state": "passed",
      "visits": [
        {
          "visit": 1,
          "entered_from": "start",
          "attempts": [
            {
              "attempt": 1,
              "item": null,
              "started_at": "2026-12-15T21:45:58.536Z",
              "ended_at": "2026-12-15T21:45:58.815Z",
              "step": {
                "sessions": [
                  {
                    "session_key": "draft.1.step",
                    "kind": "step",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "s-draft",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.1.step/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 0,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:58.536Z",
                    "ended_at": "2026-12-15T21:45:58.543Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.1.step/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.1.step/live.json"
                  }
                ]
              },
              "check": {
                "result": "PASS",
                "environmental": false,
                "duration_s": 0.232,
                "output_path": null,
                "evidence": "ok ok"
              },
              "self_checks": [],
              "judge": {
                "sessions": [
                  {
                    "session_key": "draft.1.judge",
                    "kind": "judge",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "j",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.1.judge/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 1,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:58.806Z",
                    "ended_at": "2026-12-15T21:45:58.807Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.1.judge/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.1.judge/live.json"
                  }
                ],
                "criteria": [
                  {
                    "n": 1,
                    "id": "c-file",
                    "status": "UNMET"
                  }
                ],
                "met": 0,
                "total": 1,
                "gap": false,
                "blockers": [
                  {
                    "id": "c-file",
                    "evidence": "UNMET: missing",
                    "fix": null
                  }
                ],
                "grades": [
                  {
                    "criterion": "c-file",
                    "severity": "blocker",
                    "status": "UNMET",
                    "evidence": "missing",
                    "place": "the judge gave none",
                    "fix": "the judge gave none"
                  }
                ],
                "confidence": 0.8,
                "confidence_source": "judge",
                "guard": "clean"
              },
              "gate": {
                "verdict": "RETRY",
                "route_target": "draft",
                "token": "RETRY",
                "guard": "clean"
              },
              "repeat_cause": "blocker:c-file"
            },
            {
              "attempt": 2,
              "item": null,
              "started_at": "2026-12-15T21:45:58.828Z",
              "ended_at": "2026-12-15T21:45:59.077Z",
              "step": {
                "sessions": [
                  {
                    "session_key": "draft.2.retry",
                    "kind": "retry",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "s-draft",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.2.retry/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 0,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:58.828Z",
                    "ended_at": "2026-12-15T21:45:58.835Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.2.retry/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.2.retry/live.json"
                  }
                ]
              },
              "check": {
                "result": "PASS",
                "environmental": false,
                "duration_s": 0.204,
                "output_path": null,
                "evidence": "ok ok"
              },
              "self_checks": [],
              "judge": {
                "sessions": [
                  {
                    "session_key": "draft.2.judge",
                    "kind": "judge",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "j",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.2.judge/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 1,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.068Z",
                    "ended_at": "2026-12-15T21:45:59.070Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.2.judge/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.2.judge/live.json"
                  }
                ],
                "criteria": [
                  {
                    "n": 1,
                    "id": "c-file",
                    "status": "MET"
                  }
                ],
                "met": 1,
                "total": 1,
                "gap": false,
                "blockers": [],
                "confidence": 0.8,
                "confidence_source": "judge",
                "guard": "clean"
              },
              "gate": {
                "verdict": "PROCEED",
                "route_target": "review",
                "token": "PROCEED",
                "guard": "clean"
              },
              "repeat_cause": null
            }
          ]
        },
        {
          "visit": 2,
          "entered_from": "back:review",
          "attempts": [
            {
              "attempt": 3,
              "item": null,
              "started_at": "2026-12-15T21:45:59.194Z",
              "ended_at": "2026-12-15T21:45:59.447Z",
              "step": {
                "sessions": [
                  {
                    "session_key": "draft.3.step",
                    "kind": "step",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "s-draft",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.3.step/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 0,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.194Z",
                    "ended_at": "2026-12-15T21:45:59.201Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.3.step/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.3.step/live.json"
                  }
                ]
              },
              "check": {
                "result": "PASS",
                "environmental": false,
                "duration_s": 0.206,
                "output_path": null,
                "evidence": "ok ok"
              },
              "self_checks": [],
              "judge": {
                "sessions": [
                  {
                    "session_key": "draft.3.judge",
                    "kind": "judge",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "j",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.3.judge/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 1,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.438Z",
                    "ended_at": "2026-12-15T21:45:59.439Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.3.judge/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/draft.3.judge/live.json"
                  }
                ],
                "criteria": [
                  {
                    "n": 1,
                    "id": "c-file",
                    "status": "MET"
                  }
                ],
                "met": 1,
                "total": 1,
                "gap": false,
                "blockers": [],
                "confidence": 0.8,
                "confidence_source": "judge",
                "guard": "clean"
              },
              "gate": {
                "verdict": "PROCEED",
                "route_target": "review",
                "token": "PROCEED",
                "guard": "clean"
              },
              "repeat_cause": null
            }
          ]
        }
      ],
      "cost": {
        "reported": 0.06,
        "estimated": null,
        "figure": 0.06,
        "completeness": "complete"
      },
      "duration_s": 0.781,
      "share": 0.6,
      "answered_pauses": []
    },
    {
      "name": "review",
      "state": "paused",
      "visits": [
        {
          "visit": 1,
          "entered_from": "proceed",
          "attempts": [
            {
              "attempt": 1,
              "item": null,
              "started_at": "2026-12-15T21:45:59.093Z",
              "ended_at": "2026-12-15T21:45:59.165Z",
              "step": {
                "sessions": [
                  {
                    "session_key": "review.1.step",
                    "kind": "step",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "s-review",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.1.step/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 0,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.093Z",
                    "ended_at": "2026-12-15T21:45:59.099Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.1.step/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.1.step/live.json"
                  }
                ]
              },
              "check": {
                "result": "PASS",
                "environmental": false,
                "duration_s": 0.027,
                "output_path": null,
                "evidence": null
              },
              "self_checks": [],
              "judge": {
                "sessions": [
                  {
                    "session_key": "review.1.judge",
                    "kind": "judge",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "j",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.1.judge/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 1,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.154Z",
                    "ended_at": "2026-12-15T21:45:59.156Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.1.judge/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.1.judge/live.json"
                  }
                ],
                "criteria": [
                  {
                    "n": 1,
                    "id": "c-review",
                    "status": "UNMET"
                  }
                ],
                "met": 0,
                "total": 1,
                "gap": false,
                "blockers": [
                  {
                    "id": "c-review",
                    "evidence": "UNMET: missing",
                    "fix": null
                  }
                ],
                "grades": [
                  {
                    "criterion": "c-review",
                    "severity": "blocker",
                    "status": "UNMET",
                    "evidence": "missing",
                    "place": "the judge gave none",
                    "fix": "the judge gave none"
                  }
                ],
                "confidence": 0.8,
                "confidence_source": "judge",
                "guard": "clean"
              },
              "gate": {
                "verdict": "BACK",
                "route_target": "draft",
                "token": "BACK",
                "guard": "clean"
              },
              "repeat_cause": null
            }
          ]
        },
        {
          "visit": 2,
          "entered_from": "proceed",
          "attempts": [
            {
              "attempt": 2,
              "item": null,
              "started_at": "2026-12-15T21:45:59.467Z",
              "ended_at": "2026-12-15T21:45:59.543Z",
              "step": {
                "sessions": [
                  {
                    "session_key": "review.2.step",
                    "kind": "step",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "s-review",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.2.step/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 0,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.467Z",
                    "ended_at": "2026-12-15T21:45:59.474Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.2.step/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.2.step/live.json"
                  }
                ]
              },
              "check": {
                "result": "PASS",
                "environmental": false,
                "duration_s": 0.028,
                "output_path": null,
                "evidence": null
              },
              "self_checks": [],
              "judge": {
                "sessions": [
                  {
                    "session_key": "review.2.judge",
                    "kind": "judge",
                    "executor": "claude",
                    "alias": "inherit",
                    "model": null,
                    "session_id": "j",
                    "transcript": {
                      "engine": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.2.judge/raw.jsonl",
                      "native": null,
                      "native_kind": null
                    },
                    "usage": {
                      "input_tokens": 100,
                      "output_tokens": 50,
                      "cache_read_tokens": null,
                      "cache_write_tokens": null,
                      "thinking_tokens": null,
                      "reported_cost_usd": 0.01,
                      "estimated_cost_usd": null,
                      "by_model": {},
                      "turns": 1,
                      "peak_context_tokens": null
                    },
                    "tool_calls": 1,
                    "outcome": {
                      "ok": true,
                      "timed_out": false,
                      "stalled": false,
                      "partial": null,
                      "infra_cause": null,
                      "error_kind": null
                    },
                    "started_at": "2026-12-15T21:45:59.533Z",
                    "ended_at": "2026-12-15T21:45:59.535Z",
                    "activity_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.2.judge/activity.jsonl",
                    "live_path": "/work/repo/.tempergraph/runs/demo/T-1/sessions/review.2.judge/live.json"
                  }
                ],
                "criteria": [
                  {
                    "n": 1,
                    "id": "c-review",
                    "status": "UNVERIFIABLE"
                  }
                ],
                "met": 0,
                "total": 1,
                "gap": false,
                "blockers": [
                  {
                    "id": "c-review",
                    "evidence": "UNVERIFIABLE: missing",
                    "fix": null
                  }
                ],
                "grades": [
                  {
                    "criterion": "c-review",
                    "severity": "blocker",
                    "status": "UNVERIFIABLE",
                    "evidence": "missing",
                    "place": "the judge gave none",
                    "fix": "the judge gave none"
                  }
                ],
                "confidence": 0.8,
                "confidence_source": "judge",
                "guard": "clean"
              },
              "gate": {
                "verdict": "ESCALATE",
                "route_target": "human",
                "token": "ESCALATE",
                "guard": "clean"
              },
              "repeat_cause": null
            }
          ]
        }
      ],
      "cost": {
        "reported": 0.04,
        "estimated": null,
        "figure": 0.04,
        "completeness": "complete"
      },
      "duration_s": 0.148,
      "share": 0.4,
      "answered_pauses": []
    }
  ],
  "pause": {
    "unit": "review",
    "kind": "escalation",
    "item": null,
    "reason": "unresolved_gap",
    "question": "unresolved_gap",
    "artifacts": [
      {
        "key": "verdict",
        "path": null
      }
    ],
    "blockers": [
      {
        "criterion": "c-review",
        "place": "",
        "problem": "UNVERIFIABLE: missing",
        "fix": ""
      }
    ],
    "grades": [
      {
        "criterion": "c-review",
        "severity": "blocker",
        "status": "UNVERIFIABLE",
        "evidence": "missing",
        "place": "the judge gave none",
        "fix": "the judge gave none"
      }
    ],
    "blockers_left_out": 0,
    "decisions": [
      "proceed",
      "retry",
      "back:draft",
      "stop"
    ],
    "resume": [
      "tempergraph resume demo T-1 --decision <proceed|retry|back:draft|stop> --reason <engine_defect|judge_error|environment|plan|request|other>"
    ],
    "waiting_since": "2026-12-15T21:45:59.543Z",
    "waiting_s": 0.1,
    "lines": [
      "1. [c-review]: UNVERIFIABLE: missing"
    ]
  },
  "budgets": {
    "counters": {
      "draft.retries": {
        "used": 1,
        "limit": 2,
        "cause": "blockers"
      },
      "review.retries": {
        "used": 0,
        "limit": 2
      },
      "review.loops.draft": {
        "used": 1,
        "limit": 1
      },
      "review.loops:draft": {
        "used": 1,
        "limit": 1,
        "cause": "defect_in"
      }
    },
    "run_cost_cap": {
      "limit": null,
      "left": null
    }
  },
  "health": {
    "alive": false,
    "silent_s": 0.0,
    "suspect_stall": false,
    "orphaned": false,
    "waiting_for_person_s": 0.1,
    "burn_usd_per_h": 346.8208,
    "cap_eta_min": null
  },
  "supervision": {
    "touches": [],
    "record": {
      "touches": {
        "designed": {
          "person": 0,
          "agent": 0,
          "unknown": 0,
          "pipeline": 0,
          "orchestrator": 0,
          "scheduler": 0,
          "engine": 0
        },
        "rescue": {
          "person": 0,
          "agent": 0,
          "unknown": 0,
          "pipeline": 0,
          "orchestrator": 0,
          "scheduler": 0,
          "engine": 0
        },
        "steer": {
          "person": 0,
          "agent": 0,
          "unknown": 0,
          "pipeline": 0,
          "orchestrator": 0,
          "scheduler": 0,
          "engine": 0
        },
        "engine": {
          "person": 0,
          "agent": 0,
          "unknown": 0,
          "pipeline": 0,
          "orchestrator": 0,
          "scheduler": 0,
          "engine": 0
        },
        "rescue_by_pause": {}
      },
      "undesigned": 0,
      "relayed": {
        "turn_named": 0,
        "turn_only": 0,
        "claimed": 0
      },
      "agent_own_rescues": 0,
      "wait_s": {},
      "person_wait_s": 0.0,
      "latency_s": null,
      "observations": null,
      "supervisors": {
        "sessions": 0,
        "hosts": []
      },
      "callers_unknown": 0,
      "supervision_cost": null,
      "supervision_share": null,
      "level": "observer",
      "level_by": "none",
      "kind": "supervision",
      "ts": "2026-12-15T21:45:59.550Z",
      "seq": 57,
      "thread_id": "demo/T-1",
      "segment": 0,
      "unit": null,
      "item": null,
      "attempt": null,
      "session_key": null
    },
    "hosts": [],
    "level": "observer",
    "level_by": "none",
    "designed_by": null,
    "cost": null
  },
  "loop": null,
  "events_tail": [
    "5 2026-12-15T21:45:58.523Z entered draft (visit 1, from start)",
    "9 2026-12-15T21:45:58.785Z check draft: PASS",
    "14 2026-12-15T21:45:58.815Z gate draft: RETRY -> draft",
    "15 2026-12-15T21:45:58.817Z budget retries: 1/2 (blockers)",
    "19 2026-12-15T21:45:59.048Z check draft: PASS",
    "24 2026-12-15T21:45:59.077Z gate draft: PROCEED -> review",
    "25 2026-12-15T21:45:59.084Z entered review (visit 1, from proceed)",
    "29 2026-12-15T21:45:59.134Z check review: PASS",
    "34 2026-12-15T21:45:59.165Z gate review: BACK -> draft",
    "35 2026-12-15T21:45:59.166Z budget loops:draft: 1/1 (defect_in)",
    "36 2026-12-15T21:45:59.173Z entered draft (visit 2, from back:review)",
    "40 2026-12-15T21:45:59.415Z check draft: PASS",
    "45 2026-12-15T21:45:59.447Z gate draft: PROCEED -> review",
    "46 2026-12-15T21:45:59.455Z entered review (visit 2, from proceed)",
    "50 2026-12-15T21:45:59.512Z check review: PASS",
    "55 2026-12-15T21:45:59.543Z gate review: ESCALATE -> human",
    "56 2026-12-15T21:45:59.543Z paused at review (escalation): tempergraph resume demo T-1 --decision <proceed|retry|back:draft|stop> --reason <engine_defect|judge_error|environment|plan|request|other>"
  ],
  "truncated": []
} as const

export const statsLive = {
  "schema_version": 1,
  "source": "home",
  "machines": [
    {
      "machine_id": "85a4cee8-e9fc-4f30-b964-7d2a5e5b5722",
      "label": "desk-b",
      "at": "2026-12-15T21:45:59.982Z",
      "age_s": 0.6,
      "stale": false,
      "this_machine": false
    },
    {
      "machine_id": "f97751e5-f96c-405d-aa5c-0bdbb1cc830f",
      "label": "laptop-a",
      "at": "2026-12-15T21:46:00.583Z",
      "age_s": -0.0,
      "stale": false,
      "this_machine": true
    }
  ],
  "runs": [
    {
      "thread_hash": "338612d17afb227cb20f8a2cbad702a7",
      "repo_id": "08ea6b4cc753747669a7de5be018c940",
      "workflow": "demo",
      "alias": null,
      "state": "paused",
      "unit": "review",
      "attempt": 2,
      "estimated_cost_usd": null,
      "waiting_for_person_s": 1.0,
      "waiting_on": "person",
      "machine_id": "85a4cee8-e9fc-4f30-b964-7d2a5e5b5722",
      "label": "desk-b",
      "stale": false
    },
    {
      "thread_hash": "bc7583f29f7844baddd28685c304da41",
      "repo_id": "08ea6b4cc753747669a7de5be018c940",
      "workflow": "demo",
      "alias": null,
      "state": "paused",
      "unit": "draft",
      "attempt": 1,
      "estimated_cost_usd": null,
      "waiting_for_person_s": 0.6,
      "waiting_on": "person",
      "machine_id": "85a4cee8-e9fc-4f30-b964-7d2a5e5b5722",
      "label": "desk-b",
      "stale": false
    },
    {
      "workflow": "demo",
      "alias": null,
      "state": "paused",
      "unit": "review",
      "attempt": 2,
      "estimated_cost_usd": null,
      "waiting_for_person_s": 1.0,
      "waiting_on": "person",
      "thread_id": "demo/T-1",
      "machine_id": "f97751e5-f96c-405d-aa5c-0bdbb1cc830f",
      "label": "laptop-a",
      "stale": false
    },
    {
      "workflow": "demo",
      "alias": null,
      "state": "paused",
      "unit": "draft",
      "attempt": 1,
      "estimated_cost_usd": null,
      "waiting_for_person_s": 0.6,
      "waiting_on": "person",
      "thread_id": "demo/T-8",
      "machine_id": "f97751e5-f96c-405d-aa5c-0bdbb1cc830f",
      "label": "laptop-a",
      "stale": false
    }
  ]
} as const

export const statsMachine = {
  "schema_version": 1,
  "source": "home",
  "month": "2026-12",
  "since": null,
  "totals": {
    "runs": 2,
    "threads": 2,
    "reported_usd": 0.06,
    "estimated_usd": null,
    "completeness": "complete",
    "lower_bound": false,
    "criteria_left_out": 0,
    "exits": {
      "0": 1,
      "3": 1
    }
  },
  "unknown_schema": 0,
  "synced": {
    "team": {
      "synced_at": "2026-12-15T21:46:00.442Z",
      "machines": {
        "85a4cee8-e9fc-4f30-b964-7d2a5e5b5722": {
          "label": "desk-b",
          "synced_at": "2026-12-15T21:46:00.442Z",
          "rows": 1,
          "ago_s": 0.2
        },
        "f97751e5-f96c-405d-aa5c-0bdbb1cc830f": {
          "label": "laptop-a",
          "synced_at": "2026-12-15T21:46:00.442Z",
          "rows": 1,
          "ago_s": 0.2
        }
      }
    }
  },
  "duplicate_row_ids": [],
  "by": {
    "key": "machine",
    "groups": {
      "desk-b (85a4cee8)": {
        "runs": 1,
        "threads": 1,
        "reported_usd": 0.02,
        "estimated_usd": null,
        "completeness": "complete",
        "lower_bound": false,
        "criteria_left_out": 0,
        "exits": {
          "3": 1
        }
      },
      "laptop-a (f97751e5)": {
        "runs": 1,
        "threads": 1,
        "reported_usd": 0.04,
        "estimated_usd": null,
        "completeness": "complete",
        "lower_bound": false,
        "criteria_left_out": 0,
        "exits": {
          "0": 1
        }
      }
    }
  }
} as const

export const statsProjection = {
  "schema_version": 1,
  "source": "home",
  "month": null,
  "since": null,
  "totals": {
    "runs": 2,
    "threads": 2,
    "reported_usd": 0.06,
    "estimated_usd": null,
    "completeness": "complete",
    "lower_bound": false,
    "criteria_left_out": 0,
    "exits": {
      "0": 1,
      "3": 1
    }
  },
  "unknown_schema": 0,
  "synced": {
    "team": {
      "synced_at": "2026-12-15T21:46:00.442Z",
      "machines": {
        "85a4cee8-e9fc-4f30-b964-7d2a5e5b5722": {
          "label": "desk-b",
          "synced_at": "2026-12-15T21:46:00.442Z",
          "rows": 1,
          "ago_s": 0.2
        },
        "f97751e5-f96c-405d-aa5c-0bdbb1cc830f": {
          "label": "laptop-a",
          "synced_at": "2026-12-15T21:46:00.442Z",
          "rows": 1,
          "ago_s": 0.2
        }
      }
    }
  },
  "duplicate_row_ids": [],
  "by": {
    "key": "workflow",
    "groups": {
      "demo": {
        "runs": 2,
        "threads": 2,
        "reported_usd": 0.06,
        "estimated_usd": null,
        "completeness": "complete",
        "lower_bound": false,
        "criteria_left_out": 0,
        "exits": {
          "0": 1,
          "3": 1
        }
      }
    }
  },
  "projection": [
    {
      "workflow": "demo",
      "runs": 1,
      "median_usd": 0.04,
      "p90_usd": 0.04,
      "thin": true
    }
  ]
} as const
