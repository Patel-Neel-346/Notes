<!-- # Sorting Algorithms — Complete DSA Notes in JavaScript -->

> [!info] Overview
> Deep dive into the 5 core sorting algorithms, JavaScript's built-in `.sort()` (TimSort) pitfalls, foundational sorting drills, interview-level sorting problems, and curated LeetCode / NeetCode / GFG practice — every solution includes **Pseudocode** before the **JavaScript** code.
> Related: [[DSA(NeelPatel)/JS for DSA|JS for DSA]] · [[DSA(NeelPatel)/Time&Space_Complexity|Time & Space Complexity]] · [[DSA(NeelPatel)/Sorting/TimeSheet|Sorting TimeSheet]]

---

## 1. Sorting Fundamentals & Master Reference

> [!note] Key Properties
> - **Stable Sort:** Equal elements keep their original relative order (e.g., if `[("Ali", 20), ("Sam", 20)]` is sorted by age, `"Ali"` stays before `"Sam"`). Crucial when sorting by multiple keys.
> - **In-Place Sort:** Uses $O(1)$ (or $O(\log n)$ recursion stack) extra memory instead of allocating a new $O(n)$ array.
> - **Comparison Lower Bound:** Any comparison-based sort needs at least $\Omega(n \log n)$ comparisons in the worst case.

| Algorithm | Best | Average | Worst | Space | Stable? | Key Idea |
|---|---|---|---|---|---|---|
| **Bubble Sort** | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | ✅ Yes | Adjacent swaps bubble largest element to end |
| **Selection Sort** | `O(n²)` | `O(n²)` | `O(n²)` | `O(1)` | ❌ No | Pick min from unsorted part, place at front |
| **Insertion Sort** | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | ✅ Yes | Slide each item left into sorted prefix |
| **Merge Sort** | `O(n log n)` | `O(n log n)` | `O(n log n)` | `O(n)` | ✅ Yes | Split in half, sort recursively, merge |
| **Quick Sort** | `O(n log n)` | `O(n log n)` | `O(n²)` | `O(log n)` | ❌ No | Partition around pivot, recurse left & right |
| **Counting Sort** | `O(n + k)` | `O(n + k)` | `O(n + k)` | `O(n + k)` | ✅ Yes | Non-comparison frequency counting (`k` = range) |
| **JS `.sort()` (TimSort)** | `O(n)` | `O(n log n)` | `O(n log n)` | `O(n)` | ✅ Yes | Hybrid Merge + Insertion Sort in V8 |

---

## 2. The Five Core Sorting Algorithms (Deep Dive)

### 2.1 Bubble Sort

**Intuition:** Repeatedly compare adjacent pairs `(arr[j], arr[j + 1])` and swap if out of order. After pass `i`, the `i + 1` largest elements are locked in place at the end. Adding a `swapped` flag stops early if the array is already sorted (`O(n)` best case).

**Dry Run on `[5, 3, 8, 1, 2]`:**
- Pass 1: `[3, 5, 1, 2, 8]` (`8` bubbled to end)
- Pass 2: `[3, 1, 2, 5, 8]` (`5` in place)
- Pass 3: `[1, 2, 3, 5, 8]` (`3` in place)
- Pass 4: no swaps → `break` early!

**Pseudocode:**
```text
SET n = arr.length
FOR i FROM 0 TO n - 2:
  SET swapped = false
  FOR j FROM 0 TO n - 2 - i:
    IF arr[j] > arr[j + 1]:
      SWAP arr[j] AND arr[j + 1]
      SET swapped = true
  IF NOT swapped:
    BREAK
RETURN arr
```

**JavaScript Solution:**
```js fold
function bubbleSort(arr) {
  const n = arr.length;
  for (let i = 0; i < n - 1; i++) {
    let swapped = false;
    for (let j = 0; j < n - 1 - i; j++) {
      if (arr[j] > arr[j + 1]) {
        [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
        swapped = true;
      }
    }
    if (!swapped) break; // already sorted
  }
  return arr;
}
// Time: O(n) best, O(n²) avg/worst | Space: O(1) | Stable: Yes
```

---

### 2.2 Selection Sort

**Intuition:** Divide the array into a sorted left side `[0..i-1]` and unsorted right side `[i..n-1]`. Find the index of the minimum element in `[i..n-1]` and swap it into position `i`. Makes at most $n - 1$ swaps total (good when writes are expensive), but always performs $O(n^2)$ comparisons and is **not stable** because a long-distance swap can jump over equal values.

**Pseudocode:**
```text
SET n = arr.length
FOR i FROM 0 TO n - 2:
  SET minIdx = i
  FOR j FROM i + 1 TO n - 1:
    IF arr[j] < arr[minIdx]:
      SET minIdx = j
  IF minIdx != i:
    SWAP arr[i] AND arr[minIdx]
RETURN arr
```

**JavaScript Solution:**
```js fold
function selectionSort(arr) {
  const n = arr.length;
  for (let i = 0; i < n - 1; i++) {
    let minIdx = i;
    for (let j = i + 1; j < n; j++) {
      if (arr[j] < arr[minIdx]) minIdx = j;
    }
    if (minIdx !== i) {
      [arr[i], arr[minIdx]] = [arr[minIdx], arr[i]];
    }
  }
  return arr;
}
// Time: O(n²) best/avg/worst | Space: O(1) | Stable: No
```

---

### 2.3 Insertion Sort

**Intuition:** Like sorting playing cards in your hand. Assume `arr[0]` is sorted. For each `current = arr[i]`, shift larger elements in the sorted prefix `[0..i-1]` one slot to the right until you find the exact spot for `current`. Very fast on small arrays (`n <= 32`) and nearly sorted inputs (`O(n)`).

**Pseudocode:**
```text
FOR i FROM 1 TO arr.length - 1:
  SET current = arr[i]
  SET j = i - 1
  WHILE j >= 0 AND arr[j] > current:
    arr[j + 1] = arr[j]
    DECREMENT j
  arr[j + 1] = current
RETURN arr
```

**JavaScript Solution:**
```js fold
function insertionSort(arr) {
  for (let i = 1; i < arr.length; i++) {
    const current = arr[i];
    let j = i - 1;
    while (j >= 0 && arr[j] > current) {
      arr[j + 1] = arr[j]; // shift right
      j--;
    }
    arr[j + 1] = current;
  }
  return arr;
}
// Time: O(n) best, O(n²) avg/worst | Space: O(1) | Stable: Yes
```

---

### 2.4 Merge Sort

**Intuition (Divide & Conquer):** Split the array into halves until each piece has length $\le 1$ (trivially sorted), then merge two sorted halves in linear time. Use `left[i] <= right[j]` (with `<=`, not `<`) to keep Merge Sort **stable**.

> [!info] Why Merge Sort Is Always $O(n \log n)$
> - Splitting the array of size `n` in half takes $\log_2 n$ levels before reaching single elements.
> - At **every** level of the recursion tree, merging all subarrays at that level visits all `n` elements once ($O(n)$ work per level).
> - Total work = $\text{work per level} \times \text{number of levels} = n \times \log_2 n = O(n \log n)$ in best, average, and worst cases.

**Pseudocode:**
```text
FUNCTION mergeSort(arr):
  IF arr.length <= 1: RETURN arr
  mid = floor(arr.length / 2)
  left = mergeSort(arr[0 .. mid - 1])
  right = mergeSort(arr[mid .. end])
  RETURN merge(left, right)

FUNCTION merge(left, right):
  INITIALIZE result = [], i = 0, j = 0
  WHILE i < left.length AND j < right.length:
    IF left[i] <= right[j]:
      APPEND left[i] TO result; INCREMENT i
    ELSE:
      APPEND right[j] TO result; INCREMENT j
  APPEND remaining elements of left and right TO result
  RETURN result
```

**JavaScript Solution:**
```js fold
function mergeSort(arr) {
  if (arr.length <= 1) return arr;

  const mid = Math.floor(arr.length / 2);
  const left = mergeSort(arr.slice(0, mid));
  const right = mergeSort(arr.slice(mid));

  return merge(left, right);
}

function merge(left, right) {
  const result = [];
  let i = 0, j = 0;

  while (i < left.length && j < right.length) {
    if (left[i] <= right[j]) {
      result.push(left[i++]);
    } else {
      result.push(right[j++]);
    }
  }
  while (i < left.length) result.push(left[i++]);
  while (j < right.length) result.push(right[j++]);
  return result;
}
// Time: O(n log n) best/avg/worst | Space: O(n) | Stable: Yes
```

---

### 2.5 Quick Sort

**Intuition (Divide & Conquer):** Pick a `pivot`, partition elements so `< pivot` are on the left and `>= pivot` are on the right (the pivot lands in its final sorted index), then recursively sort both sides.
- **Worst case $O(n^2)$** occurs when the pivot is always the smallest or largest element (e.g., already sorted array with last-element pivot). Randomized pivot selection prevents this in practice.

**Version A — Simple (Extra Memory):**

**Pseudocode:**
```text
FUNCTION quickSort(arr):
  IF arr.length <= 1: RETURN arr
  pivot = arr[last]
  left = elements < pivot
  right = elements >= pivot (excluding pivot)
  RETURN [...quickSort(left), pivot, ...quickSort(right)]
```

**JavaScript Solution (Simple):**
```js fold
function quickSort(arr) {
  if (arr.length <= 1) return arr;

  const pivot = arr[arr.length - 1];
  const left = [], right = [];
  for (let i = 0; i < arr.length - 1; i++) {
    if (arr[i] < pivot) left.push(arr[i]);
    else right.push(arr[i]);
  }
  return [...quickSort(left), pivot, ...quickSort(right)];
}
// Time: O(n log n) avg, O(n²) worst | Space: O(n) | Stable: Yes here, No in-place
```

**Version B — In-Place Lomuto Partition (Interview Standard):**

**Pseudocode:**
```text
FUNCTION quickSortInPlace(arr, low, high):
  IF low < high:
    p = partition(arr, low, high)
    quickSortInPlace(arr, low, p - 1)
    quickSortInPlace(arr, p + 1, high)
  RETURN arr

FUNCTION partition(arr, low, high):
  // Optional optimization: swap random index in [low..high] with high
  pivot = arr[high]
  i = low - 1
  FOR j FROM low TO high - 1:
    IF arr[j] < pivot:
      INCREMENT i
      SWAP arr[i] AND arr[j]
  SWAP arr[i + 1] AND arr[high]
  RETURN i + 1
```

**JavaScript Solution (In-Place):**
```js fold
function quickSortInPlace(arr, low = 0, high = arr.length - 1) {
  if (low < high) {
    const p = partition(arr, low, high);
    quickSortInPlace(arr, low, p - 1);
    quickSortInPlace(arr, p + 1, high);
  }
  return arr;
}

function partition(arr, low, high) {
  // Random pivot avoids O(n²) on already-sorted input
  const randIdx = low + Math.floor(Math.random() * (high - low + 1));
  [arr[randIdx], arr[high]] = [arr[high], arr[randIdx]];

  const pivot = arr[high];
  let i = low - 1;
  for (let j = low; j < high; j++) {
    if (arr[j] < pivot) {
      i++;
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
  }
  [arr[i + 1], arr[high]] = [arr[high], arr[i + 1]];
  return i + 1;
}
// Time: O(n log n) avg, O(n²) worst | Space: O(log n) call stack | Stable: No
```

---

### 2.6 JavaScript's Built-in `.sort()` (Important Trap!)

```js
[10, 9, 1, 100].sort();                // [1, 10, 100, 9]  ❌ WRONG: converts to strings!
[10, 9, 1, 100].sort((a, b) => a - b); // [1, 9, 10, 100]  ✅ ascending
[10, 9, 1, 100].sort((a, b) => b - a); // [100, 10, 9, 1]  ✅ descending
```

> [!warning] Mutation Note
> `arr.sort(...)` mutates `arr` in place! Use `[...arr].sort((a, b) => a - b)` (or `arr.toSorted((a, b) => a - b)` in ES2023+) to preserve the original array.
> Comparator contract:
> - `< 0` → `a` comes before `b`
> - `> 0` → `b` comes before `a`
> - `0` → keep relative order (V8 uses TimSort, which is stable since ES2019)

---

## 3. Basic Practice Drills (From Part 4)

### Drill 1: Test All 5 Sorts Against Edge Cases

**Pseudocode:**
```text
DEFINE testCases = [[], [1], [1,2,3,4], [5,4,3,2,1], [3,1,2,3,1]]
FOR EACH sortFn IN [bubbleSort, selectionSort, insertionSort, mergeSort, quickSortInPlace]:
  FOR EACH tc IN testCases:
    RUN sortFn on a copy of tc
    VERIFY result equals [...tc].sort((a, b) => a - b)
```

**JavaScript Solution:**
```js fold
function runSortTests() {
  const testCases = [
    [],
    [42],
    [1, 2, 3, 4, 5],
    [5, 4, 3, 2, 1],
    [3, 1, 2, 3, 1, 0],
  ];
  const sorters = [bubbleSort, selectionSort, insertionSort, mergeSort, quickSortInPlace];

  for (const sortFn of sorters) {
    for (const tc of testCases) {
      const actual = sortFn([...tc]);
      const expected = [...tc].sort((a, b) => a - b);
      const ok = JSON.stringify(actual) === JSON.stringify(expected);
      if (!ok) throw new Error(`${sortFn.name} failed on ${tc}: got ${actual}`);
    }
  }
  console.log("All 5 sorts passed every edge case!");
}
```

---

### Drill 2: Bubble Sort Pass-by-Pass Trace

**Pseudocode:**
```text
RUN bubbleSort
AT THE END OF EACH OUTER PASS i:
  PRINT pass number and current array snapshot
```

**JavaScript Solution:**
```js fold
function bubbleSortTrace(arr) {
  const a = [...arr];
  const n = a.length;
  for (let i = 0; i < n - 1; i++) {
    let swapped = false;
    for (let j = 0; j < n - 1 - i; j++) {
      if (a[j] > a[j + 1]) {
        [a[j], a[j + 1]] = [a[j + 1], a[j]];
        swapped = true;
      }
    }
    console.log(`Pass ${i + 1}:`, [...a]);
    if (!swapped) break;
  }
  return a;
}
```

---

### Drill 3: Modify Sorts for Descending Order (Comparator Pattern)

Instead of rewriting 5 separate functions, pass a comparator `(a, b) => b - a` (or flip `<` / `>`).

**Pseudocode:**
```text
// General rule: replace "left > right" with "cmp(left, right) > 0"
// Ascending:  cmp(a, b) = a - b
// Descending: cmp(a, b) = b - a
```

**JavaScript Solution:**
```js fold
function insertionSortDesc(arr) {
  for (let i = 1; i < arr.length; i++) {
    const current = arr[i];
    let j = i - 1;
    while (j >= 0 && arr[j] < current) { // flipped > to <
      arr[j + 1] = arr[j];
      j--;
    }
    arr[j + 1] = current;
  }
  return arr;
}

function mergeSortWithCmp(arr, cmp = (a, b) => a - b) {
  if (arr.length <= 1) return arr;
  const mid = Math.floor(arr.length / 2);
  const left = mergeSortWithCmp(arr.slice(0, mid), cmp);
  const right = mergeSortWithCmp(arr.slice(mid), cmp);

  const res = [];
  let i = 0, j = 0;
  while (i < left.length && j < right.length) {
    if (cmp(left[i], right[j]) <= 0) res.push(left[i++]);
    else res.push(right[j++]);
  }
  while (i < left.length) res.push(left[i++]);
  while (j < right.length) res.push(right[j++]);
  return res;
}
// Usage: mergeSortWithCmp([5, 1, 9, 2], (a, b) => b - a) -> [9, 5, 2, 1]
```

---

### Drill 4: Count Comparisons & Swaps on the Same Array

**Pseudocode:**
```text
RESET comparisons = 0, swaps = 0
RUN each algorithm, incrementing counters on every comparison and swap/shift
RETURN { sorted, comparisons, swaps }
```

**JavaScript Solution:**
```js fold
function instrumentSorts(input) {
  const bubbleStats = () => {
    const a = [...input];
    let comparisons = 0, swaps = 0;
    for (let i = 0; i < a.length - 1; i++) {
      let swapped = false;
      for (let j = 0; j < a.length - 1 - i; j++) {
        comparisons++;
        if (a[j] > a[j + 1]) {
          [a[j], a[j + 1]] = [a[j + 1], a[j]];
          swaps++;
          swapped = true;
        }
      }
      if (!swapped) break;
    }
    return { comparisons, swaps };
  };

  const selectionStats = () => {
    const a = [...input];
    let comparisons = 0, swaps = 0;
    for (let i = 0; i < a.length - 1; i++) {
      let minIdx = i;
      for (let j = i + 1; j < a.length; j++) {
        comparisons++;
        if (a[j] < a[minIdx]) minIdx = j;
      }
      if (minIdx !== i) {
        [a[i], a[minIdx]] = [a[minIdx], a[i]];
        swaps++;
      }
    }
    return { comparisons, swaps };
  };

  return {
    bubble: bubbleStats(),
    selection: selectionStats(),
  };
}
```

---

### Drill 5: Sort an Array of Objects by Property

**Pseudocode:**
```text
COPY users array
SORT with comparator:
  IF a.age != b.age: RETURN a.age - b.age
  ELSE: RETURN a.name.localeCompare(b.name) // tie-breaker
```

**JavaScript Solution:**
```js fold
const users = [
  { name: "Sam", age: 30 },
  { name: "Ali", age: 22 },
  { name: "Zoe", age: 22 },
];

const byAgeThenName = [...users].sort((a, b) => {
  if (a.age !== b.age) return a.age - b.age;
  return a.name.localeCompare(b.name);
});
// [{ name: 'Ali', age: 22 }, { name: 'Zoe', age: 22 }, { name: 'Sam', age: 30 }]
```

---

## 4. Core / Interview Sorting Practice Problems

### 4.1 Sort Colors — Dutch National Flag (LeetCode 75, Medium)
- Link: [Sort Colors — LeetCode 75](https://leetcode.com/problems/sort-colors/description/)
- **Problem:** Sort an array containing only `0`, `1`, and `2` in-place in one pass ($O(n)$ time, $O(1)$ space).

**Pseudocode:**
```text
SET low = 0, mid = 0, high = nums.length - 1
WHILE mid <= high:
  IF nums[mid] == 0:
    SWAP nums[low] AND nums[mid]
    INCREMENT low, INCREMENT mid
  ELSE IF nums[mid] == 1:
    INCREMENT mid
  ELSE (nums[mid] == 2):
    SWAP nums[mid] AND nums[high]
    DECREMENT high   // do NOT increment mid because swapped element is unexamined
```

**JavaScript Solution:**
```js fold
function sortColors(nums) {
  let low = 0, mid = 0, high = nums.length - 1;
  while (mid <= high) {
    if (nums[mid] === 0) {
      [nums[low], nums[mid]] = [nums[mid], nums[low]];
      low++;
      mid++;
    } else if (nums[mid] === 1) {
      mid++;
    } else {
      [nums[mid], nums[high]] = [nums[high], nums[mid]];
      high--;
    }
  }
  return nums;
}
// Time: O(n), Space: O(1)
```

---

### 4.2 Merge Sorted Array In-Place (LeetCode 88, Easy)
- Link: [Merge Sorted Array — LeetCode 88](https://leetcode.com/problems/merge-sorted-array/description/)
- **Problem:** Merge sorted `nums2` (size `n`) into sorted `nums1` (size `m + n` with trailing zeros) in-place.

**Pseudocode:**
```text
SET i = m - 1, j = n - 1, k = m + n - 1
WHILE j >= 0:
  IF i >= 0 AND nums1[i] > nums2[j]:
    nums1[k] = nums1[i]; DECREMENT i
  ELSE:
    nums1[k] = nums2[j]; DECREMENT j
  DECREMENT k
```

**JavaScript Solution:**
```js fold
function mergeSortedArrays(nums1, m, nums2, n) {
  let i = m - 1;
  let j = n - 1;
  let k = m + n - 1;

  while (j >= 0) {
    if (i >= 0 && nums1[i] > nums2[j]) {
      nums1[k--] = nums1[i--];
    } else {
      nums1[k--] = nums2[j--];
    }
  }
  return nums1;
}
// Time: O(m + n), Space: O(1)
```

---

### 4.3 Merge Intervals (LeetCode 56, Medium)
- Link: [Merge Intervals — LeetCode 56](https://leetcode.com/problems/merge-intervals/description/)
- **Problem:** Given intervals `[start, end]`, merge all overlapping intervals.

**Pseudocode:**
```text
IF intervals is empty: RETURN []
SORT intervals by start time ascending
INITIALIZE merged = [intervals[0]]
FOR i FROM 1 TO intervals.length - 1:
  last = merged[merged.length - 1]
  IF intervals[i][0] <= last[1]:
    last[1] = max(last[1], intervals[i][1])
  ELSE:
    APPEND intervals[i] TO merged
RETURN merged
```

**JavaScript Solution:**
```js fold
function mergeIntervals(intervals) {
  if (intervals.length === 0) return [];
  intervals.sort((a, b) => a[0] - b[0]);

  const merged = [intervals[0]];
  for (let i = 1; i < intervals.length; i++) {
    const last = merged[merged.length - 1];
    if (intervals[i][0] <= last[1]) {
      last[1] = Math.max(last[1], intervals[i][1]);
    } else {
      merged.push(intervals[i]);
    }
  }
  return merged;
}
// Time: O(n log n), Space: O(n) for output
```

---

### 4.4 Kth Largest Element Using Quickselect (LeetCode 215, Medium)
- Link: [Kth Largest Element in an Array — LeetCode 215](https://leetcode.com/problems/kth-largest-element-in-an-array/description/)
- **Idea:** Instead of sorting both halves like Quick Sort, Quickselect only recurses into the side that contains index `n - k`.

**Pseudocode:**
```text
SET targetIdx = nums.length - k
SET low = 0, high = nums.length - 1
WHILE low <= high:
  p = partition(nums, low, high)
  IF p == targetIdx: RETURN nums[p]
  ELSE IF p < targetIdx: low = p + 1
  ELSE: high = p - 1
```

**JavaScript Solution:**
```js fold
function findKthLargest(nums, k) {
  const targetIdx = nums.length - k;
  let low = 0, high = nums.length - 1;

  while (low <= high) {
    const p = partition(nums, low, high); // uses randomized Lomuto partition from §2.5
    if (p === targetIdx) return nums[p];
    if (p < targetIdx) low = p + 1;
    else high = p - 1;
  }
}
// Time: O(n) average, O(n²) worst | Space: O(1)
```

---

### 4.5 Largest Number — Custom Comparator (LeetCode 179, Medium)
- Link: [Largest Number — LeetCode 179](https://leetcode.com/problems/largest-number/description/)
- **Problem:** Arrange non-negative integers to form the largest possible number string (e.g., `[3, 30, 34, 5, 9]` → `"9534330"`).

**Pseudocode:**
```text
CONVERT all numbers to strings
SORT strings with custom comparator:
  Compare (b + a) vs (a + b) — put whichever concatenation is larger first
IF sorted[0] == "0": RETURN "0"   // handles [0, 0]
RETURN sorted joined as ""
```

**JavaScript Solution:**
```js fold
function largestNumber(nums) {
  const strs = nums.map(String);
  strs.sort((a, b) => (b + a).localeCompare(a + b));
  if (strs[0] === "0") return "0";
  return strs.join("");
}
// Time: O(n log n · k) where k is avg digit length | Space: O(n · k)
```

---

### 4.6 Count Inversions Using Merge Sort (GFG, Medium)
- Link: [Count Inversions — GeeksforGeeks](https://www.geeksforgeeks.org/problems/inversion-of-array-1587115620/1)
- **Idea:** Whenever `left[i] > right[j]` during the merge step, every remaining element in `left[i..]` is also greater than `right[j]`, adding `left.length - i` inversions at once.

**Pseudocode:**
```text
FUNCTION countInversions(arr):
  IF arr.length <= 1: RETURN { sorted: arr, count: 0 }
  mid = floor(arr.length / 2)
  L = countInversions(arr[0..mid-1])
  R = countInversions(arr[mid..end])
  M = mergeAndCount(L.sorted, R.sorted)
  RETURN { sorted: M.merged, count: L.count + R.count + M.inversions }
```

**JavaScript Solution:**
```js fold
function countInversions(arr) {
  function sortAndCount(sub) {
    if (sub.length <= 1) return { sorted: sub, count: 0 };
    const mid = Math.floor(sub.length / 2);
    const left = sortAndCount(sub.slice(0, mid));
    const right = sortAndCount(sub.slice(mid));

    const merged = [];
    let i = 0, j = 0, inv = 0;
    while (i < left.sorted.length && j < right.sorted.length) {
      if (left.sorted[i] <= right.sorted[j]) {
        merged.push(left.sorted[i++]);
      } else {
        inv += left.sorted.length - i; // all remaining items in left > right[j]
        merged.push(right.sorted[j++]);
      }
    }
    while (i < left.sorted.length) merged.push(left.sorted[i++]);
    while (j < right.sorted.length) merged.push(right.sorted[j++]);

    return { sorted: merged, count: left.count + right.count + inv };
  }
  return sortAndCount(arr).count;
}
// Time: O(n log n), Space: O(n)
```

---

## 5. Topic-Related LeetCode / NeetCode / GFG Problem List

| # | Problem | Source | Difficulty | Pattern | Link |
|---|---|---|---|---|---|
| 1 | Merge Sorted Array | LeetCode 88 | Easy | Reverse Two-Pointer Merge | [Link](https://leetcode.com/problems/merge-sorted-array/description/) |
| 2 | Contains Duplicate | LeetCode 217 | Easy | Sort + Adjacent Check / Set | [Link](https://leetcode.com/problems/contains-duplicate/description/) |
| 3 | Valid Anagram | LeetCode 242 | Easy | Sort / Frequency Map | [Link](https://leetcode.com/problems/valid-anagram/description/) |
| 4 | Majority Element | LeetCode 169 | Easy | Sort (`nums[n/2]`) / Boyer-Moore | [Link](https://leetcode.com/problems/majority-element/description/) |
| 5 | Sort Colors | LeetCode 75 | Medium | 3-Way Partition (Dutch Flag) | [Link](https://leetcode.com/problems/sort-colors/description/) |
| 6 | Sort an Array | LeetCode 912 | Medium | Merge Sort / Heap Sort | [Link](https://leetcode.com/problems/sort-an-array/description/) |
| 7 | Merge Intervals | LeetCode 56 | Medium | Sort by Start + Sweep | [Link](https://leetcode.com/problems/merge-intervals/description/) |
| 8 | Non-overlapping Intervals | LeetCode 435 | Medium | Sort by End + Greedy | [Link](https://leetcode.com/problems/non-overlapping-intervals/description/) |
| 9 | Kth Largest Element in an Array | LeetCode 215 | Medium | Quickselect / Min-Heap | [Link](https://leetcode.com/problems/kth-largest-element-in-an-array/description/) |
| 10 | Largest Number | LeetCode 179 | Medium | Custom Comparator | [Link](https://leetcode.com/problems/largest-number/description/) |
| 11 | Sort List | LeetCode 148 | Medium | Merge Sort on Linked List | [Link](https://leetcode.com/problems/sort-list/description/) |
| 12 | Count Inversions | GeeksforGeeks | Medium | Merge Sort Modification | [Link](https://www.geeksforgeeks.org/problems/inversion-of-array-1587115620/1) |
