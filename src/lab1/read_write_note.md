# Writer Starvation（寫者飢餓）筆記

## 什麼是 writer starvation？
- 在 Readers–Writers Lock（RWLock）中，**writer 一直拿不到寫鎖**、等待時間可能無上界（甚至永遠等不到）就叫 writer starvation。
- 常見於 **reader-preference（讀者優先）** 的設計：
  - 只要沒有 writer 正在寫，reader 可以持續進來並併發讀。
  - 如果「新的 readers 不斷到達」，writer 可能一直被擋住，因為 active readers 永遠不會降到 0。

---

## 為什麼會發生？（以 reader-preference 為例）
典型行為：
1. 一批 readers 取得 read lock 開始讀。
2. writer 到達，開始等待（必須等 readers 全部離開）。
3. 但又有新的 readers 到達，因為沒有 writer “正在寫”，它們仍可取得 read lock。
4. readers 連續不斷 → writer 等不到 active readers = 0 → writer starvation。

關鍵原因：
- **允許新 reader 插隊** 到已等待的 writer 前面。

---

## 怎麼解決 writer starvation？

### 解法 A：Writer-preference（寫者優先）
核心規則：
- **只要有 writer 在等待，就阻止新的 readers 進入**。

常見實作要點（概念）：
- 增加 `waiting_writers` 計數、`writer_active` 狀態。
- `read_acquire()` 需要等待條件：
  - `while writer_active or waiting_writers > 0: wait()`
- `write_acquire()`：
  - `waiting_writers += 1`
  - 等到 `active_readers == 0` 且 `writer_active == False`
  - 進入寫入後 `waiting_writers -= 1`、`writer_active = True`

優點：
- writer 不會被無限插隊 → 大幅降低 writer starvation 風險。

代價：
- 可能造成 **reader starvation**（若 writers 連續不斷到達，readers 可能長期被擋住）。

---

### 解法 B：Fair / FIFO RWLock（公平鎖、排隊）
核心規則：
- 依照到達順序（或公平策略）排隊，避免任何一方無限插隊，保證 **bounded waiting**。

常見概念：
- 使用「turnstile / queue」讓 reader 和 writer 都必須排隊進入。
- readers 可以成批進入（batching），但不能插到等待中的 writer 前面。

優點：
- 同時避免 writer starvation 與 reader starvation（兩邊等待時間有上界）。

代價：
- 實作更複雜；公平性通常會犧牲一點吞吐量。

---

### 解法 C：折衷策略（Batching / Phase-fair / Aging）
目標：
- 保留讀多時的吞吐量，同時保證 writers 不會永遠等。

例子（概念）：
- **Batching**：放行一批 readers 後，若有 writers 等待，優先讓 writer 進。
- **Aging/timeout**：writer 等待超過門檻後提升優先權，阻止新 readers 進入。

優點：
- 效能與公平性折衷。

代價：
- 需要更多狀態與策略設計。

---

## Writer-preference 會導致 reader starvation 嗎？
- **有可能**。
- 原因：writer-preference 會在 `waiting_writers > 0` 時擋住新 readers；若 writers 持續湧入，readers 可能長期進不去。
- 更精準的說法：
  - writer-preference 解決 writer starvation，但可能把風險轉移成 reader starvation。
  - 想避免兩邊 starvation → 用 **fair/FIFO** 或 **phase-fair/batching** 來保證 bounded waiting。

---

## 一句 TA-friendly 的回答模板
>「我們目前的 RWLock 是 reader-preference，所以可能 writer starvation，因為新的 readers 會插隊。解法是改成 writer-preference（只要有 writer 等待就不放新 readers），或做公平鎖（FIFO/turnstile）保證 bounded waiting，避免任何一方飢餓。」
