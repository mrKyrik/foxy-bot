# Bare-except narrow slice: web/api voice ownership (t_589d9864)

## Scope
`web/api/main.py` — the bare `except:` points at lines 1151, 1174, 1197 inside
`delete_voice_room_force` (DELETE `/api/voice_rooms/{channel_id}`) and
`kick_voice_room_user` (POST `/api/voice_rooms/{channel_id}/kick/{user_id}`).

## Impact analysis (before)
- Both endpoints first check `private_voice_rooms.owner_id == req_user_id`;
  on a DB error the check left `is_owner=False` and returned unauthorized (fail-closed).
- The dashboard caller is at a single point: `web/dashboard/src/components/RoomAdminPanel.jsx`
  (DELETE line 38, kick line 57). The response contract looks at the `data.success` / `data.error`
  fields — error texts and fields did not change.
- The file has no logger infrastructure; since the file-wide error-logging form is `print(...)`
  (e.g. line 154), the same form was used.

## Change
Three bare `except:` → `except Exception as e:` + a `print(...)` log.
- 1151/1197 (ownership): on error the flow is the same — `is_owner` stays False, the unauthorized
  message is returned. The only difference is that the error is now logged. BaseException (KeyboardInterrupt etc.)
  is no longer swallowed and propagates; since all normal DB errors are Exception subclasses, the
  fail-closed contract is preserved.
- 1174 (DB cleanup after deletion): the behaviour in this card was PRESERVED — even on error,
  `{"success": True, ...}` is returned, only the error is logged.

## Separate-card note (behaviour-change suggestion)
At point 1174, if the Discord channel was deleted but the DB row could not be cleaned, the user is told
"başarıyla silindi"; the row remains in the DB. If desired, returning `{"error": ...}` on error
could be considered in a separate card; in this card it was not touched, per the contract.

## Verification
- `python -m py_compile web/api/main.py tests/test_voice_owner_fail_closed.py` OK
- `grep -n "except:" web/api/main.py` → no results (bare except 0 file-wide)
- New `tests/test_voice_owner_fail_closed.py`: with a broken fake DB connection (raising RuntimeError),
  delete/kick unauthorized return (2 tests passed). The Discord call is never
  reached.
- The SQL/Discord flow did not change (diff is only the except blocks).
