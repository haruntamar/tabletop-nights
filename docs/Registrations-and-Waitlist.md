# 🎫 Registrations and waitlist

How a seat is taken, how the queue works, and why an event can never be overbooked. This page covers
FR-13 – FR-16 and the queries Q-06 and Q-07.

> [!NOTE]
> The SQL on this page is finished and runs in CI (`db/sql/ahmet_registrations.sql`). The pages that call it
> are in progress (issues #27 – #30, owner Ahmet Arif Akçay). The diagrams describe the rules the pages
> must follow.

## The idea in one picture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/waitlist-dark.svg">
  <img src="assets/waitlist-light.svg" width="100%"
       alt="An event with four seats is full: A, B, C and D are confirmed, E, F and G are waitlisted in the order they registered. When B cancels, E is confirmed in the same transaction and F and G become first and second.">
</picture>

Two facts carry the whole design:

- **Cancelling changes the `status`; it does not delete the row.** The history of an event stays complete
  and a user can register again later. Only a host removing a participant deletes a registration.
- **The queue position is not stored.** It is the order of `registered_at` among the waitlisted rows, so no
  cancellation can leave a gap or a duplicate position.

## The life of a registration

One row of `event_registrations`, from the first click to the end of the evening.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> confirmed: registers, a seat is free
    [*] --> waitlisted: registers, the event is full
    waitlisted --> confirmed: a confirmed user cancels and this user is first in the queue
    confirmed --> cancelled: cancels
    waitlisted --> cancelled: leaves the queue
    confirmed --> [*]: host removes the participant before the event, the row is deleted
    cancelled --> confirmed: registers again, a seat is free
    cancelled --> waitlisted: registers again, the event is full
    confirmed --> attended: host marks attendance after the event
    confirmed --> no_show: host marks attendance after the event
    attended --> [*]
    no_show --> [*]

    classDef seat fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E
    classDef off fill:#E9ECEF,stroke:#868E96,color:#1A1B1E
    class confirmed, waitlisted, attended, no_show seat
    class cancelled off
```

`confirmed`, `waitlisted` and `cancelled` are the values of the `status` column. `attended` and `no_show`
are the values of the `attendance` column, which a CHECK constraint allows only on confirmed rows:

```sql
CONSTRAINT event_registrations_attendance_confirmed
    CHECK (attendance IS NULL OR status = 'confirmed')
```

## Registering without overbooking

The danger is two people asking for the last seat at the same moment. If both count the confirmed
registrations before either has inserted, both see a free seat.

The fix is one line: lock the event row before counting. The second transaction waits at the lock until the
first one commits, and then counts again.

```mermaid
sequenceDiagram
    autonumber
    actor A as Ayşe
    participant P as PostgreSQL
    actor B as Burak

    Note over A,B: The event has max_players = 4 and 3 confirmed registrations

    A->>P: BEGIN
    A->>P: SELECT ... FROM events WHERE event_id = 7 FOR UPDATE
    P-->>A: row locked
    B->>P: BEGIN
    B->>P: SELECT ... FROM events WHERE event_id = 7 FOR UPDATE
    Note over P,B: Burak waits for the lock
    rect rgba(156,54,181,0.12)
        A->>P: count confirmed (3 of 4), INSERT status = confirmed
        A->>P: COMMIT
    end
    P-->>B: row locked
    rect rgba(156,54,181,0.12)
        B->>P: count confirmed (4 of 4), INSERT status = waitlisted
        B->>P: COMMIT
    end
    Note over A,B: 4 confirmed, 1 waitlisted. The limit holds
```

With $C(e)$ the confirmed registrations of event $e$, the lock makes the count and the insert one atomic
step per event, so this holds at every moment:

```math
|C(e)| \;\le\; \texttt{max\_players}(e)
```

<details>
<summary><b>The SQL of FR-14</b></summary>

```sql
BEGIN;
SELECT event_id, max_players FROM events WHERE event_id = %(event)s FOR UPDATE;

INSERT INTO event_registrations (event_id, user_id, status)
SELECT e.event_id, %(user)s,
       CASE WHEN (SELECT COUNT(*) FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.status = 'confirmed') < e.max_players
            THEN 'confirmed' ELSE 'waitlisted' END
FROM events e
WHERE e.event_id = %(event)s AND e.status = 'scheduled' AND e.start_time > now()
ON CONFLICT (event_id, user_id) DO UPDATE
    SET status = EXCLUDED.status, registered_at = now(), updated_at = now(), attendance = NULL
    WHERE event_registrations.status = 'cancelled'
RETURNING event_id, user_id, status;
COMMIT;
```

`WHERE e.status = 'scheduled' AND e.start_time > now()` refuses cancelled and past events. `ON CONFLICT`
lets a user who cancelled earlier register again; `registered_at` is reset, so he joins the end of the queue.

</details>

## Cancelling and promoting

Freeing a seat and giving it away are one transaction. No other session ever sees the seat free while the
first person in the queue is still waiting.

```mermaid
flowchart LR
    A["User cancels,<br/>or host removes him"]:::regs --> B(["BEGIN"]):::db
    B --> U["UPDATE status = 'cancelled'<br/>(DELETE when the host removes)"]:::regs
    U --> D{"Was the registration<br/>confirmed?"}:::regs
    D -- "no, it was waitlisted" --> K(["COMMIT<br/>the queue is one shorter"]):::db
    D -- yes --> W{"Is anyone<br/>waitlisted?"}:::regs
    W -- no --> K2(["COMMIT<br/>one seat is free"]):::db
    W -- yes --> P["Select the waitlisted row with the<br/>earliest registered_at FOR UPDATE,<br/>set it to 'confirmed'"]:::regs
    P --> K3(["COMMIT<br/>the seat has a new owner"]):::db
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

## Waitlist position (Q-06)

The position of user $u$ in the waitlist $W(e)$ of event $e$ is the number of waitlisted users who
registered no later than $u$:

```math
\text{position}(u, e) \;=\; \bigl|\{\, w \in W(e) \;:\; \texttt{registered\_at}(w) \le \texttt{registered\_at}(u) \,\}\bigr|
```

In SQL this is a window function, computed when the page is shown:

```sql
SELECT p.display_name, r.registered_at,
       ROW_NUMBER() OVER (PARTITION BY r.event_id ORDER BY r.registered_at) AS waitlist_position
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = %s AND r.status = 'waitlisted'
ORDER BY waitlist_position;
```

> [!TIP]
> Because the position is derived, the picture at the top needs no extra work: when B cancels and E is
> promoted, F and G are first and second simply because E is no longer waitlisted.

## Games for the night (FR-13)

A participant offers a copy from his own collection; the host decides. One row of `event_games`:

```mermaid
stateDiagram-v2
    direction LR
    [*] --> pending: the owner offers his copy
    pending --> approved: host approves
    pending --> rejected: host rejects
    approved --> [*]: the game is planned for the event
    rejected --> [*]

    classDef seat fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E
    classDef off fill:#E9ECEF,stroke:#868E96,color:#1A1B1E
    class pending, approved seat
    class rejected off
```

A copy can be offered only by its owner, and only if the owner is the host or a confirmed participant of
the event. The offer disappears with the copy (`ON DELETE CASCADE` from `collection_items`).

## Reliability of participants (Q-07)

Before the event, the host sees how reliable each confirmed participant has been at **other** events. The
query joins `event_registrations` with itself: once for the participants of this event, once for their
history.

```math
\text{no-show rate}(u) \;=\; 100 \times \frac{\text{no-shows}(u)}{\text{attended}(u) + \text{no-shows}(u)}
```

A participant without any marked attendance has no rate: `NULLIF` turns the division by zero into `NULL`,
so "no history" is not mistaken for 0 %.

## Where each rule is enforced

| Rule | Enforced by | Requirement |
|---|---|---|
| One registration per user and event | `PRIMARY KEY (event_id, user_id)` | FR-14 |
| Status is one of three values | `CHECK (status IN ('confirmed', 'waitlisted', 'cancelled'))` | FR-14 |
| Never more confirmed users than seats | `SELECT ... FOR UPDATE` on the event row, in the same transaction as the insert | FR-14, NFR-07 |
| No registration for cancelled or past events | `WHERE` clause of the insert | FR-14 |
| A freed seat goes to the first in the queue | Cancel and promotion in one transaction | FR-15, NFR-08 |
| Attendance only for confirmed registrations | `CHECK (attendance IS NULL OR status = 'confirmed')` | FR-16 |
| A game offer needs its owner at the event | Checked in the transaction that inserts the offer | FR-13 |
| Registrations vanish with the event or the user | `ON DELETE CASCADE` on both foreign keys | FR-11, FR-03 |
