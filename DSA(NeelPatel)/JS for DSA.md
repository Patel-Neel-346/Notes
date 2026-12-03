<!-- # JavaScript for DSA — Toolkit, Patterns & Roadmap -->

> [!info] Overview
> Essential JavaScript toolkit, array/string operations, common pitfalls, pre-LeetCode checklist, and NeetCode pattern roadmap for solving DSA problems in JS.
> Related notes: [[DSA(NeelPatel)/Time&Space_Complexity|Time & Space Complexity]] · [[DSA(NeelPatel)/Loops/Loops|Loops]] · [[DSA(NeelPatel)/Sorting/Sorting|Sorting]] · [[DSA(NeelPatel)/HashMap/HashMap|HashMap]]

---

## 1. Array Toolkit (Mutating vs. Non-Mutating)

### Mutating Methods (Change the Original Array)

```js
arr.push(x);                          // add to end — O(1) amortized
arr.pop();                            // remove from end — O(1)
arr.shift();                          // remove from front — O(n) (shifts all elements)
arr.unshift(x);                       // add to front — O(n) (shifts all elements)
arr.splice(start, deleteCount, ...x); // insert/remove in middle — O(n)
arr.sort((a, b) => a - b);            // sorts in-place — O(n log n)
arr.reverse();                        // reverses in-place — O(n)
arr.fill(0);                          // fills in-place — O(n)
```

### Non-Mutating Methods (Return a New Value/Array)

```js
arr.slice(1, 3);       // copy of [1..2] (end excluded) — O(n)
arr.concat(other);     // or [...arr, ...other] — O(n)
arr.map(fn);           // transform every element — O(n)
arr.filter(fn);        // keep elements passing predicate — O(n)
arr.reduce(fn, init);  // collapse to single value — O(n)
arr.join("-");         // array -> string — O(n)
[...arr].reverse();    // reverse a copy, keep original — O(n)
[...arr].sort((a, b) => a - b); // sort a copy, keep original — O(n log n)
```

### Creating Arrays & 2D Grids

```js
new Array(5).fill(0);                               // [0, 0, 0, 0, 0]
Array.from({ length: 5 }, (_, i) => i);             // [0, 1, 2, 3, 4]
Array.from({ length: 3 }, () => Array(4).fill(0));  // 3x4 grid (independent rows)
```

> [!danger] 2D Grid Reference Trap
> Never create a 2D array with `new Array(3).fill([])` — every row shares the **exact same array reference**.
> ```js
> const bad = new Array(3).fill([]);
> bad[0].push(1);
> console.log(bad); // [[1], [1], [1]]  <-- BUG!
> ```

---

## 2. String Toolkit

Strings in JavaScript are **immutable** — you cannot modify `str[i]` in place. Build characters in an array and `.join("")` at the end (repeated `str += ch` inside large loops can degrade toward $O(n^2)$).

```js
str.split("");                   // string -> array of chars
arr.join("");                    // array -> string
str.slice(1, 4);                 // substring [1..3]
str.substring(1, 4);             // substring [1..3]
str.indexOf("a");                // first index or -1 — O(n)
str.includes("ab");              // boolean — O(n)
str.toLowerCase();               // lowercase copy
str.trim();                      // strip surrounding whitespace
str.charCodeAt(0);               // 'a' -> 97, 'A' -> 65, '0' -> 48
String.fromCharCode(97);         // 97 -> 'a'
str.charCodeAt(i) - 97;          // lowercase letter -> 0..25 frequency array index
str.replace(/[^a-z0-9]/gi, "");  // strip non-alphanumeric chars
```

---

## 3. Destructuring, Spread & Math Helpers

```js
// Swapping without a temporary variable
let [a, b] = [1, 2];
[a, b] = [b, a];

// Shallow copy & merge
const copy = [...arr];
const merged = [...arr1, ...arr2];
const gridCopy = grid.map(row => [...row]); // shallow copy rows of a 2D grid

// Math helpers
Math.floor(7 / 2);         // 3  (JS has NO integer division operator)
Math.trunc(-7 / 2);        // -3 (truncates toward 0, unlike Math.floor -> -4)
Math.max(a, b);
Math.min(a, b);
Math.abs(-3);
Infinity; -Infinity;       // best initializers for min/max tracking
Number.MAX_SAFE_INTEGER;
x % 2 === 0;               // even check
```

---

## 4. Built-in Operation Costs in JS

| Operation | Time Complexity | Notes |
|---|---|---|
| `arr[i]` | `O(1)` | Direct index access |
| `arr.push()` / `arr.pop()` | `O(1)` amortized | End of array |
| `arr.shift()` / `arr.unshift()` | `O(n)` | Shifts all elements — use a `head` pointer for large queues |
| `arr.includes()` / `arr.indexOf()` | `O(n)` | Linear scan |
| `arr.slice()` / `arr.concat()` / `[...arr]` | `O(n)` | Copies elements |
| `arr.sort(cmp)` | `O(n log n)` | TimSort in V8 |
| `Map` / `Set` (`get`, `set`, `has`, `delete`) | `O(1)` avg | Hash-based |
| `str += ch` in a loop | Up to `O(n²)` | Prefer `parts.push(ch)` then `parts.join("")` |

---

## 5. JavaScript Gotchas That Cost Hours

> [!warning] Watch Out for These 7 JS Traps
> 1. **`.sort()` without a comparator sorts lexicographically (as strings):** `[10, 9, 1, 100].sort()` gives `[1, 10, 100, 9]`. Always pass `(a, b) => a - b`.
> 2. **`arr1 === arr2` compares references, not values.**
> 3. **<code>==</code> performs type coercion** (`0 == ""` is `true`). Always use <code>===</code> and `!==`.
> 4. **`forEach`, `map`, and `filter` cannot be stopped early** with `break` or `continue`.
> 5. **`for...in` on arrays yields string keys (`"0"`, `"1"`)** and can pick up inherited properties — avoid it on arrays.
> 6. **`[...grid]` only shallow-copies the outer array.** Inner rows still share references unless you use `grid.map(r => [...r])`.
> 7. **`slice(start, end)` vs `splice(start, deleteCount)`** — `slice` does not mutate and takes an exclusive end index; `splice` mutates and takes a count.

---

## 6. "Which Pattern Should I Use?" Cheat Sheet

| If the problem says… | Think… |
|---|---|
| `"duplicate"`, `"seen before"`, `"unique"` | `Set` |
| `"count"`, `"frequency"`, `"anagram"` | `Map` / frequency counter |
| `"two numbers add up to"` (unsorted) | `Map` (complement lookup) |
| Sorted array, pair or triplet | Two Pointers |
| `"longest / shortest / max subarray or substring"` | Sliding Window |
| `"subarray sum equals k"` | Prefix Sum + `Map` |
| Brackets, `"next greater"`, undo operations | Stack / Monotonic Stack |
| Sorted array, or `"minimum value that works"` | Binary Search |
| `"level by level"`, `"shortest path"` (unweighted) | BFS with a Queue |
| `"all combinations / subsets / permutations"` | Backtracking |
| `"top k"`, `"kth largest"`, `"closest k"` | Heap / Priority Queue (or Bucket Sort) |
| `"count regions / islands / connected"` | DFS / BFS on Graph or Grid |
| `"min / max / number of ways"` with overlapping subproblems | Dynamic Programming |
| `"overlapping intervals"`, `"meetings"` | Sort by start time, then sweep |
| Tree problem | Recursion: base case, solve left, solve right, combine |

---

## 7. Pre-LeetCode Checklist & Study Roadmap

### Pre-LeetCode Readiness Checklist
- [ ] I can write `for`, `while`, `for...of`, and `for...in` without looking.
- [ ] I know when to use each loop and why `forEach` cannot `break`.
- [ ] I can explain what `map`, `filter`, and `reduce` return.
- [ ] I finished at least 6 star/number patterns from [[DSA(NeelPatel)/Loops/Loops|Loops]].
- [ ] I can build a frequency counter with both an `Object` and a `Map`.
- [ ] I can solve Two Sum with a `Map` from memory.
- [ ] I can write all 5 core sorting algorithms from memory and state their complexities.

### NeetCode / DSA Study Order

| Step | Topic | Why This Order |
|---|---|---|
| 1 | Loops, Arrays & Hashing | Foundation of every solution |
| 2 | Sorting | Enables binary search, intervals, two pointers |
| 3 | Two Pointers | First step beyond $O(n^2)$ brute force |
| 4 | Stack | Simple LIFO structure, many monotonic patterns |
| 5 | Binary Search | $O(\log n)$ thinking & search on answer |
| 6 | Sliding Window | Combines two pointers + hashing |
| 7 | Linked List | Pointers and in-place node manipulation |
| 8 | Trees (DFS, BFS) | Makes recursion natural |
| 9 | Tries & Heap / Priority Queue | Specialized structures |
| 10 | Backtracking | Recursion with choices (choose / explore / un-choose) |
| 11 | Graphs (BFS, DFS, Grids) | Trees generalized with `visited` sets |
| 12 | Dynamic Programming | Recursion + memoization / tabulation |
| 13 | Greedy, Intervals & Bit Tricks | Pattern optimization topics |
