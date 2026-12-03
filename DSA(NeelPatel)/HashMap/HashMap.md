<!-- # HashMaps, Map, Object & Set in JavaScript — Complete DSA Notes -->

> [!info] Overview
> Deep dive into HashMaps in JavaScript (`Object`, `Map`, `Set`), iteration & conversion cheat sheets, creation patterns, common traps, the 5 core DSA patterns, warm-up drills, solved LeetCode / NeetCode problems (with **Pseudocode + JS**), and a curated 20-problem LeetCode tracker.
> Related: [[DSA(NeelPatel)/JS for DSA|JS for DSA]] · [[DSA(NeelPatel)/Time&Space_Complexity|Time & Space Complexity]] · [[DSA(NeelPatel)/HashMap/TimeSheet|HashMap TimeSheet]]

---

## 1. HashMap Mental Model: `Object` vs `Map` vs `Set`

A **HashMap** stores `key → value` pairs and provides **$O(1)$ average** insertion, lookup, and deletion via hashing. JavaScript gives you two structures for key-value storage — plain **`Object` (`{}`)** and **`Map`** — plus **`Set`** for unique values.

### 1.1 Core Operations Side by Side

| Task | `Object` (`{}`) | `Map` | `Set` (values only) |
|---|---|---|---|
| Create | `const obj = {};` | `const map = new Map();` | `const set = new Set();` |
| Initialize | `{ a: 1, b: 2 }` | `new Map([["a", 1], ["b", 2]])` | `new Set([1, 2, 3])` |
| Add / Update | `obj[k] = val` | `map.set(k, val)` | `set.add(val)` |
| Read | `obj[k]` | `map.get(k)` | — |
| Check exists | `Object.hasOwn(obj, k)` / `k in obj` | `map.has(k)` | `set.has(val)` |
| Delete | `delete obj[k]` | `map.delete(k)` | `set.delete(val)` |
| Size | `Object.keys(obj).length` | `map.size` (`O(1)`) | `set.size` (`O(1)`) |
| Clear all | `obj = {}` | `map.clear()` | `set.clear()` |

### 1.2 Key Differences: `Object` vs `Map`

```js
const obj = {};
const map = new Map();

// 1. Key Type Coercion
obj[1] = "a";
obj["1"] = "b";
console.log(obj);        // { '1': 'b' }  -> 1 and '1' collide as the SAME key!

map.set(1, "a");
map.set("1", "b");
console.log(map.size);   // 2             -> 1 and '1' are DIFFERENT keys!

// 2. Objects / Arrays as Keys (Map only, matched by reference)
const keyObj = { id: 1 };
map.set(keyObj, "user one");
map.get(keyObj);         // "user one"
map.get({ id: 1 });      // undefined (different object reference!)

// 3. Inherited Keys Trap on Plain Objects
const o = {};
console.log("toString" in o);            // true  (inherited from Object.prototype!)
console.log(Object.hasOwn(o, "toString")); // false
const safe = Object.create(null);        // clean dictionary with NO prototype
console.log("toString" in safe);         // false

// 4. Printing / Serialization
console.log(JSON.stringify(obj));        // '{"1":"b"}'
console.log(JSON.stringify(map));        // '{}' (Map doesn't JSON-stringify; use [...map])
```

| Dimension | `Object` | `Map` |
|---|---|---|
| **Key types** | Strings & Symbols only (numbers coerce to strings) | Any type (numbers, booleans, objects, functions) |
| **Key order** | Integer-like keys sort first, then insertion order | Strictly insertion order |
| **Size** | Manual (`Object.keys(obj).length` = $O(n)$) | `map.size` ($O(1)$) |
| **Frequent add/delete** | Okay | Faster / optimized for hash mutations |
| **Inherited keys?** | Yes (`toString`, `constructor`) unless `Object.create(null)` | None |

> [!tip] DSA Rule of Thumb
> Use `Object` (or `Object.create(null)`) for quick string/lowercase-letter frequency counts. Use `Map` whenever keys are numbers, you add/delete often, order matters, or keys might collide with prototype names like `"constructor"`.

---

## 2. Iteration & Conversion Cheat Sheet

### 2.1 How to Iterate Over Every Structure

| Structure | `for...of` | `for...in` | `forEach` |
|---|---|---|---|
| **Array** | Values (`for (const v of arr)`) | Indexes as strings (**avoid**) | `(val, idx) => ...` |
| **String** | Characters (`for (const ch of str)`) | Indexes as strings (rarely useful) | Not available |
| **Set** | Values (`for (const v of set)`) | Does not work | `(val) => ...` |
| **Map** | `[key, val]` pairs (`for (const [k, v] of map)`) | Does not work | `(val, key) => ...` (**value first!**) |
| **Object** | Error! Use `Object.entries(obj)` | Keys (`for (const k in obj)`) | Not available |

```js
// Quick examples
for (const [k, v] of map) console.log(k, v);
for (const k of map.keys()) console.log(k);
for (const v of map.values()) console.log(v);
map.forEach((v, k) => console.log(k, v)); // NOTE: value is 1st arg, key is 2nd!

for (const [k, v] of Object.entries(obj)) console.log(k, v);
```

### 2.2 Converting Between Structures

```js
[...set];                                        // Set -> Array
new Set(arr);                                    // Array -> Set (deduplicates)
[...map];                                        // Map -> Array of [key, value]
[...map.keys()];                                 // Map -> Array of keys
[...map.values()];                               // Map -> Array of values
Object.fromEntries(map);                         // Map -> Object
new Map(Object.entries(obj));                    // Object -> Map
Object.entries(obj).sort((a, b) => b[1] - a[1]); // Object sorted by value desc
[...map].sort((a, b) => b[1] - a[1]);            // Map sorted by value desc (returns array)
```

---

## 3. Creation Patterns & Common Mistakes

### 3.1 Building HashMaps (Basic → Advanced)

```js
// One-liner lookup table: id -> user
const users = [{ id: 1, name: "Ali" }, { id: 2, name: "Sam" }];
const byId = new Map(users.map(u => [u.id, u]));
const byIdObj = Object.fromEntries(users.map(u => [u.id, u]));

// Value -> index lookup
const nums = [4, 9, 7];
const indexOf = new Map(nums.map((n, i) => [n, i]));

// Frequency map with reduce
const freq = [..."banana"].reduce(
  (m, ch) => m.set(ch, (m.get(ch) ?? 0) + 1),
  new Map()
);

// Default value pattern (use ?? instead of || because 0 is falsy!)
obj[ch] = (obj[ch] ?? 0) + 1;
map.set(ch, (map.get(ch) ?? 0) + 1);

// Grouping (Map of arrays)
if (!groups.has(key)) groups.set(key, []);
groups.get(key).push(item);

// Logical nullish assignment on an Object
groupsObj[key] ??= [];
groupsObj[key].push(item);

// Composite key for grids / pairs (arrays compare by reference, so serialize to string)
const visited = new Set();
visited.add(`${row},${col}`);
visited.has(`${row},${col}`);

// Built-in Map.groupBy (Node 21+ / modern environments)
// Map.groupBy([1, 2, 3, 4], n => (n % 2 === 0 ? "even" : "odd"));
```

### 3.2 Six Common HashMap Mistakes

> [!warning] Avoid These Bugs
> 1. **Missing default value:** `freq[ch]++` when `freq[ch]` is `undefined` produces **`NaN`**.
> 2. **Using `||` when `0` is a valid value:** `0 || default` triggers the fallback; use `??`.
> 3. **Using arrays/objects as keys expecting value equality:** `map.has([1, 2])` is `false` even after `map.set([1, 2], true)`. Encode as `"1,2"`.
> 4. **Using `for...in` on an `Array` or `Map`:** Gives string indexes on arrays and nothing on `Map`.
> 5. **Calling `JSON.stringify(map)`:** Prints `"{}"`. Spread first: `JSON.stringify([...map])`.
> 6. **Checking existence with `if (map.get(k))`:** Fails if the stored value is `0`, `""`, or `false`. Always use `if (map.has(k))`.

---

## 4. The 5 Core HashMap Patterns

| Pattern | Core Idea | Classic Problems |
|---|---|---|
| **1. Seen Set** | Ask *"Have I seen this before?"* | Contains Duplicate, First Repeated Char |
| **2. Frequency Counter** | Count occurrences of each item | Valid Anagram, Ransom Note, Top K Frequent |
| **3. Complement Lookup** | Store past items; look up `target - cur` | Two Sum, 4Sum II |
| **4. Grouping by Key** | Compute a signature/key; bucket items under it | Group Anagrams, Group by Length |
| **5. Prefix Sum Map** | Store running sums (or counts/first index) | Subarray Sum Equals K, Contiguous Array |

---

## 5. Basic Practice Problems (Warm-Up + Core JS Drills)

### B1. Count Word Frequency in a Sentence

**Pseudocode:**
```text
SPLIT sentence by whitespace into words
CREATE freq = new Map()
FOR EACH word IN words:
  IF word is empty: CONTINUE
  freq.set(word, (freq.get(word) ?? 0) + 1)
RETURN freq
```

**JavaScript Solution:**
```js fold
function wordFrequency(sentence) {
  const freq = new Map();
  for (const word of sentence.toLowerCase().trim().split(/\s+/)) {
    if (!word) continue;
    freq.set(word, (freq.get(word) ?? 0) + 1);
  }
  return freq;
}
// Time: O(n), Space: O(w) where w = unique words
```

---

### B2. Check If Two Strings Are Anagrams (Compare Frequency Maps)

**Pseudocode:**
```text
IF s.length != t.length: RETURN false
CREATE freq = new Map()
FOR EACH ch IN s:
  freq.set(ch, (freq.get(ch) ?? 0) + 1)
FOR EACH ch IN t:
  IF NOT freq.has(ch) OR freq.get(ch) == 0: RETURN false
  freq.set(ch, freq.get(ch) - 1)
RETURN true
```

**JavaScript Solution:**
```js fold
function areAnagrams(s, t) {
  if (s.length !== t.length) return false;
  const freq = new Map();
  for (const ch of s) freq.set(ch, (freq.get(ch) ?? 0) + 1);
  for (const ch of t) {
    const count = freq.get(ch) ?? 0;
    if (count === 0) return false;
    freq.set(ch, count - 1);
  }
  return true;
}
// Time: O(n), Space: O(k) where k = alphabet size
```

---

### B3. First Non-Repeating Character in a String (LeetCode 387)
- Link: [First Unique Character in a String — LeetCode 387](https://leetcode.com/problems/first-unique-character-in-a-string/description/)

**Pseudocode:**
```text
CREATE freq = new Map()
FOR EACH ch IN s:
  freq.set(ch, (freq.get(ch) ?? 0) + 1)
FOR i FROM 0 TO s.length - 1:
  IF freq.get(s[i]) == 1: RETURN i
RETURN -1
```

**JavaScript Solution:**
```js fold
function firstUniqChar(s) {
  const freq = new Map();
  for (const ch of s) freq.set(ch, (freq.get(ch) ?? 0) + 1);

  for (let i = 0; i < s.length; i++) {
    if (freq.get(s[i]) === 1) return i;
  }
  return -1;
}
// Time: O(n), Space: O(1) (at most 26 lowercase letters)
```

---

### B4. Find All Duplicates in an Array

**Pseudocode:**
```text
CREATE seen = new Set(), duplicates = new Set()
FOR EACH n IN nums:
  IF seen.has(n): ADD n TO duplicates
  ELSE: ADD n TO seen
RETURN [...duplicates]
```

**JavaScript Solution:**
```js fold
function findAllDuplicates(nums) {
  const seen = new Set();
  const duplicates = new Set();
  for (const n of nums) {
    if (seen.has(n)) duplicates.add(n);
    else seen.add(n);
  }
  return [...duplicates];
}
// Time: O(n), Space: O(n)
```

---

### B5. First Repeated Character in a String (Using `Set`)

**Pseudocode:**
```text
CREATE seen = new Set()
FOR EACH ch IN s:
  IF seen.has(ch): RETURN ch
  ADD ch TO seen
RETURN null
```

**JavaScript Solution:**
```js fold
function firstRepeatedChar(s) {
  const seen = new Set();
  for (const ch of s) {
    if (seen.has(ch)) return ch;
    seen.add(ch);
  }
  return null;
}
// Time: O(n), Space: O(min(n, alphabet))
```

---

### B6. Group Words by Length (and by First Letter)

**Pseudocode:**
```text
CREATE groups = new Map()
FOR EACH word IN words:
  key = word.length   // (or word[0] for grouping by first letter)
  IF NOT groups.has(key): groups.set(key, [])
  groups.get(key).push(word)
RETURN groups
```

**JavaScript Solution:**
```js fold
function groupByLength(words) {
  const groups = new Map();
  for (const w of words) {
    const key = w.length;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(w);
  }
  return groups;
}
// Group by first letter: replace `w.length` with `w[0]`
// Time: O(n), Space: O(n)
```

---

### B7. Find the Most Frequent Element in an Array

**Pseudocode:**
```text
IF nums is empty: RETURN null
CREATE freq = new Map()
FOR EACH n IN nums:
  freq.set(n, (freq.get(n) ?? 0) + 1)
SET bestKey = null, bestCount = 0
FOR EACH [key, count] IN freq:
  IF count > bestCount:
    bestKey = key; bestCount = count
RETURN bestKey
```

**JavaScript Solution:**
```js fold
function mostFrequent(nums) {
  if (nums.length === 0) return null;
  const freq = new Map();
  for (const n of nums) freq.set(n, (freq.get(n) ?? 0) + 1);

  let bestKey = null, bestCount = 0;
  for (const [key, count] of freq) {
    if (count > bestCount) {
      bestKey = key;
      bestCount = count;
    }
  }
  return bestKey;
}
// Time: O(n), Space: O(n)
```

---

### B8. Intersection of Two Arrays (LeetCode 349)
- Link: [Intersection of Two Arrays — LeetCode 349](https://leetcode.com/problems/intersection-of-two-arrays/description/)

**Pseudocode:**
```text
CREATE set1 = new Set(nums1)
CREATE result = new Set()
FOR EACH n IN nums2:
  IF set1.has(n): ADD n TO result
RETURN [...result]
```

**JavaScript Solution:**
```js fold
function intersection(nums1, nums2) {
  const set1 = new Set(nums1);
  const result = new Set();
  for (const n of nums2) {
    if (set1.has(n)) result.add(n);
  }
  return [...result];
}
// Time: O(n + m), Space: O(n + m)
```

---

### B9. Convert `Object ↔ Map`, Sort Frequency Map, & `NaN` Fix Drills

**Pseudocode:**
```text
1. Convert { a: 1, b: 2 } -> Map, set c: 3, convert back to Object
2. Build frequency Map from ['a','b','a','c','b','a'] and sort entries descending by count
3. Print string characters with index using [...str].entries()
4. Fix undefined++ (NaN) with ?? 0 and Object.hasOwn check
```

**JavaScript Solution:**
```js fold
// 1. Object <-> Map round-trip
const obj = { a: 1, b: 2 };
const m = new Map(Object.entries(obj));
m.set("c", 3);
const backToObj = Object.fromEntries(m); // { a: 1, b: 2, c: 3 }

// 2. Frequency Map sorted by count (highest first)
const chars = ["a", "b", "a", "c", "b", "a"];
const freq = new Map();
for (const ch of chars) freq.set(ch, (freq.get(ch) ?? 0) + 1);
const sorted = [...freq].sort((a, b) => b[1] - a[1]); // [['a',3], ['b',2], ['c',1]]

// 3. String char + index via entries()
for (const [idx, ch] of [..."hey"].entries()) {
  console.log(idx, ch);
}

// 4. Fixing freq[ch]++ NaN bug
const bad = {};
bad["x"]++; // NaN (undefined + 1)

const fix1 = {};
fix1["x"] = (fix1["x"] ?? 0) + 1; // 1

const fix2 = new Map();
fix2.set("x", (fix2.get("x") ?? 0) + 1); // 1
```

---

## 6. Core LeetCode / NeetCode HashMap Problems (With Solutions)

### 6.1 Contains Duplicate (LeetCode 217, Easy)
- Link: [Contains Duplicate — LeetCode 217](https://leetcode.com/problems/contains-duplicate/description/)
- **Pattern:** Seen Set

**Pseudocode:**
```text
CREATE seen = new Set()
FOR EACH n IN nums:
  IF seen.has(n): RETURN true
  seen.add(n)
RETURN false
```

**JavaScript Solution:**
```js fold
function containsDuplicate(nums) {
  const seen = new Set();
  for (const n of nums) {
    if (seen.has(n)) return true;
    seen.add(n);
  }
  return false;
}
// One-liner (slightly less early-exit efficient): return new Set(nums).size !== nums.length;
// Time: O(n), Space: O(n)
```

---

### 6.2 Two Sum (LeetCode 1, Easy)
- Link: [Two Sum — LeetCode 1](https://leetcode.com/problems/two-sum/description/)
- **Pattern:** Complement Lookup (`value → index`)
- **Dry Run (`nums = [2, 7, 11, 15], target = 9`):**
  - `i = 0` (`2`): `need = 7`, not in `seen` → store `2 → 0`.
  - `i = 1` (`7`): `need = 2`, found in `seen` at `0` → return `[0, 1]`.
  - Checking **before** storing ensures an element cannot pair with itself.

**Pseudocode:**
```text
CREATE seen = new Map()  // value -> index
FOR i FROM 0 TO nums.length - 1:
  need = target - nums[i]
  IF seen.has(need):
    RETURN [seen.get(need), i]
  seen.set(nums[i], i)
RETURN []
```

**JavaScript Solution:**
```js fold
function twoSum(nums, target) {
  const seen = new Map();
  for (let i = 0; i < nums.length; i++) {
    const need = target - nums[i];
    if (seen.has(need)) return [seen.get(need), i];
    seen.set(nums[i], i);
  }
  return [];
}
// Time: O(n), Space: O(n)
```

---

### 6.3 Group Anagrams (LeetCode 49, Medium)
- Link: [Group Anagrams — LeetCode 49](https://leetcode.com/problems/group-anagrams/description/)
- **Pattern:** Grouping by Signature Key

**Pseudocode:**
```text
CREATE groups = new Map()
FOR EACH word IN strs:
  // Option A: sorted string key -> O(k log k)
  // Option B: 26-letter frequency signature "1#0#2#..." -> O(k)
  key = computeSignature(word)
  IF NOT groups.has(key): groups.set(key, [])
  groups.get(key).push(word)
RETURN [...groups.values()]
```

**JavaScript Solution:**
```js fold
// Approach 1: Sorted key — O(n · k log k)
function groupAnagramsSorted(strs) {
  const groups = new Map();
  for (const word of strs) {
    const key = word.split("").sort().join("");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(word);
  }
  return [...groups.values()];
}

// Approach 2 (Optimal): 26-count signature — O(n · k)
function groupAnagrams(strs) {
  const groups = new Map();
  for (const word of strs) {
    const counts = new Array(26).fill(0);
    for (let i = 0; i < word.length; i++) {
      counts[word.charCodeAt(i) - 97]++;
    }
    const key = counts.join("#");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(word);
  }
  return [...groups.values()];
}
// Time: O(n · k), Space: O(n · k)
```

---

### 6.4 Top K Frequent Elements (LeetCode 347, Medium)
- Link: [Top K Frequent Elements — LeetCode 347](https://leetcode.com/problems/top-k-frequent-elements/description/)
- **Pattern:** Frequency Map + Bucket Sort ($O(n)$)

**Pseudocode:**
```text
CREATE count = new Map()
FOR EACH n IN nums: count[n]++
CREATE buckets = array of (nums.length + 1) empty arrays
FOR EACH [num, freq] IN count:
  APPEND num TO buckets[freq]
INITIALIZE result = []
FOR f FROM buckets.length - 1 DOWN TO 0 WHILE result.length < k:
  FOR EACH num IN buckets[f]:
    APPEND num TO result
    IF result.length == k: BREAK
RETURN result
```

**JavaScript Solution:**
```js fold
function topKFrequent(nums, k) {
  const count = new Map();
  for (const n of nums) count.set(n, (count.get(n) ?? 0) + 1);

  const buckets = Array.from({ length: nums.length + 1 }, () => []);
  for (const [num, freq] of count) {
    buckets[freq].push(num);
  }

  const result = [];
  for (let f = buckets.length - 1; f >= 0 && result.length < k; f--) {
    for (const num of buckets[f]) {
      result.push(num);
      if (result.length === k) break;
    }
  }
  return result;
}
// Time: O(n), Space: O(n)
```

---

### 6.5 Longest Consecutive Sequence (LeetCode 128, Medium)
- Link: [Longest Consecutive Sequence — LeetCode 128](https://leetcode.com/problems/longest-consecutive-sequence/description/)
- **Pattern:** Sequence-Start Set ($O(n)$)

**Pseudocode:**
```text
CREATE set = new Set(nums)
SET best = 0
FOR EACH n IN set:
  IF NOT set.has(n - 1):   // n is the start of a streak
    cur = n, len = 1
    WHILE set.has(cur + 1):
      INCREMENT cur, INCREMENT len
    best = max(best, len)
RETURN best
```

**JavaScript Solution:**
```js fold
function longestConsecutive(nums) {
  const set = new Set(nums);
  let best = 0;

  for (const n of set) {
    if (!set.has(n - 1)) { // only start from the beginning of a sequence
      let cur = n;
      let len = 1;
      while (set.has(cur + 1)) {
        cur++;
        len++;
      }
      best = Math.max(best, len);
    }
  }
  return best;
}
// Time: O(n) (each number visited at most twice), Space: O(n)
```

---

### 6.6 Subarray Sum Equals K (LeetCode 560, Medium)
- Link: [Subarray Sum Equals K — LeetCode 560](https://leetcode.com/problems/subarray-sum-equals-k/description/)
- **Pattern:** Prefix Sum + `Map` (`prefixSum → frequency`)
- **Dry Run (`nums = [1, 1, 1], k = 2`):**
  - Init `prefixCount = {0: 1}` (empty prefix).
  - `n = 1`: `sum = 1`, `sum - k = -1` (0 matches) → `prefixCount = {0: 1, 1: 1}`.
  - `n = 1`: `sum = 2`, `sum - k = 0` (`+1` match) → `count = 1`, `prefixCount = {0: 1, 1: 1, 2: 1}`.
  - `n = 1`: `sum = 3`, `sum - k = 1` (`+1` match) → `count = 2`.

**Pseudocode:**
```text
CREATE prefixCount = new Map([[0, 1]])
SET sum = 0, count = 0
FOR EACH n IN nums:
  sum = sum + n
  count = count + (prefixCount.get(sum - k) ?? 0)
  prefixCount.set(sum, (prefixCount.get(sum) ?? 0) + 1)
RETURN count
```

**JavaScript Solution:**
```js fold
function subarraySum(nums, k) {
  const prefixCount = new Map([[0, 1]]);
  let sum = 0, count = 0;

  for (const n of nums) {
    sum += n;
    count += prefixCount.get(sum - k) ?? 0;
    prefixCount.set(sum, (prefixCount.get(sum) ?? 0) + 1);
  }
  return count;
}
// Time: O(n), Space: O(n)
```

---

### 6.7 Isomorphic Strings (LeetCode 205, Easy)
- Link: [Isomorphic Strings — LeetCode 205](https://leetcode.com/problems/isomorphic-strings/description/)
- **Pattern:** Bijective Two-Map Mapping (`s → t` and `t → s`)

**Pseudocode:**
```text
IF s.length != t.length: RETURN false
CREATE mapST = new Map(), mapTS = new Map()
FOR i FROM 0 TO s.length - 1:
  c1 = s[i], c2 = t[i]
  IF (mapST.has(c1) AND mapST.get(c1) != c2) OR (mapTS.has(c2) AND mapTS.get(c2) != c1):
    RETURN false
  mapST.set(c1, c2)
  mapTS.set(c2, c1)
RETURN true
```

**JavaScript Solution:**
```js fold
function isIsomorphic(s, t) {
  if (s.length !== t.length) return false;
  const mapST = new Map();
  const mapTS = new Map();

  for (let i = 0; i < s.length; i++) {
    const c1 = s[i], c2 = t[i];
    if (
      (mapST.has(c1) && mapST.get(c1) !== c2) ||
      (mapTS.has(c2) && mapTS.get(c2) !== c1)
    ) {
      return false;
    }
    mapST.set(c1, c2);
    mapTS.set(c2, c1);
  }
  return true;
}
// Time: O(n), Space: O(1)
```

---

### 6.8 Longest Substring Without Repeating Characters (LeetCode 3, Medium)
- Link: [Longest Substring Without Repeating Characters — LeetCode 3](https://leetcode.com/problems/longest-substring-without-repeating-characters/description/)
- **Pattern:** HashMap (`char → lastIndex`) + Sliding Window

**Pseudocode:**
```text
CREATE lastSeen = new Map()
SET left = 0, best = 0
FOR right FROM 0 TO s.length - 1:
  ch = s[right]
  IF lastSeen.has(ch) AND lastSeen.get(ch) >= left:
    left = lastSeen.get(ch) + 1
  lastSeen.set(ch, right)
  best = max(best, right - left + 1)
RETURN best
```

**JavaScript Solution:**
```js fold
function lengthOfLongestSubstring(s) {
  const lastSeen = new Map();
  let left = 0, best = 0;

  for (let right = 0; right < s.length; right++) {
    const ch = s[right];
    if (lastSeen.has(ch) && lastSeen.get(ch) >= left) {
      left = lastSeen.get(ch) + 1;
    }
    lastSeen.set(ch, right);
    best = Math.max(best, right - left + 1);
  }
  return best;
}
// Time: O(n), Space: O(min(n, charset))
```

---

## 7. Complete LeetCode / NeetCode Problem List & Practice Routine

### Recommended Practice Routine
1. Finish all Warm-Ups (`§5`) in one sitting.
2. Solve the **Easy** list (one per day): state the brute force first, then ask *"What is my key, and what is my value?"*
3. State time and space complexity after every problem, and re-solve from memory the next day.
4. Move to **Medium** once the Easy problems feel effortless.

### Easy Problems

| # | Problem | Pattern | Key Hint | Link |
|---|---|---|---|---|
| 217 | Contains Duplicate | Seen Set | Track seen elements in a `Set` | [Link](https://leetcode.com/problems/contains-duplicate/description/) |
| 242 | Valid Anagram | Frequency | Count `+1` for `s`, `-1` for `t` | [Link](https://leetcode.com/problems/valid-anagram/description/) |
| 1 | Two Sum | Complement | Store `value → index` in `Map` | [Link](https://leetcode.com/problems/two-sum/description/) |
| 383 | Ransom Note | Frequency | Count `magazine`, subtract for `ransomNote` | [Link](https://leetcode.com/problems/ransom-note/description/) |
| 387 | First Unique Character in a String | Frequency | Count first, then scan for count `1` | [Link](https://leetcode.com/problems/first-unique-character-in-a-string/description/) |
| 349 | Intersection of Two Arrays | Set | Put `nums1` in `Set`, check `nums2` | [Link](https://leetcode.com/problems/intersection-of-two-arrays/description/) |
| 169 | Majority Element | Frequency | Frequency map (or Boyer-Moore $O(1)$ space) | [Link](https://leetcode.com/problems/majority-element/description/) |
| 205 | Isomorphic Strings | Two Maps | Map `s→t` and `t→s` consistently | [Link](https://leetcode.com/problems/isomorphic-strings/description/) |
| 290 | Word Pattern | Two Maps | Same bijection pattern with words | [Link](https://leetcode.com/problems/word-pattern/description/) |
| 136 | Single Number | Frequency / Set | Frequency count (or XOR `^` in $O(1)$ space) | [Link](https://leetcode.com/problems/single-number/description/) |

### Medium Problems

| # | Problem | Pattern | Key Hint | Link |
|---|---|---|---|---|
| 49 | Group Anagrams | Grouping | Group by sorted word or 26-count key | [Link](https://leetcode.com/problems/group-anagrams/description/) |
| 347 | Top K Frequent Elements | Frequency + Buckets | Bucket sort by frequency | [Link](https://leetcode.com/problems/top-k-frequent-elements/description/) |
| 128 | Longest Consecutive Sequence | Set | Only start streaks when `!set.has(n - 1)` | [Link](https://leetcode.com/problems/longest-consecutive-sequence/description/) |
| 560 | Subarray Sum Equals K | Prefix Sum Map | Look up `sum - k` in `prefixCount` | [Link](https://leetcode.com/problems/subarray-sum-equals-k/description/) |
| 454 | 4Sum II | Complement | Store all `a + b` sums, look up `-(c + d)` | [Link](https://leetcode.com/problems/4sum-ii/description/) |
| 3 | Longest Substring Without Repeating Characters | Map + Sliding Window | Store last seen index of each char | [Link](https://leetcode.com/problems/longest-substring-without-repeating-characters/description/) |
| 138 | Copy List with Random Pointer | Map (`old → new`) | Clone all nodes first, then wire pointers | [Link](https://leetcode.com/problems/copy-list-with-random-pointer/description/) |
| 36 | Valid Sudoku | Seen Set | Track seen values per row, col, and 3×3 box | [Link](https://leetcode.com/problems/valid-sudoku/description/) |
| 525 | Contiguous Array | Prefix Sum Map | Treat `0` as `-1`, store earliest index of `sum` | [Link](https://leetcode.com/problems/contiguous-array/description/) |
| 692 | Top K Frequent Words | Frequency + Sort | Sort by count desc, then lexicographically | [Link](https://leetcode.com/problems/top-k-frequent-words/description/) |
