<!-- # JavaScript Loops & Iteration — Complete DSA Notes -->

> [!info] Overview
> Complete guide to all JavaScript loop constructs and array iterators for DSA, including nested loop patterns, basic loop practice, array method drills, and topic-related practice problems — every solution includes **Pseudocode** followed by **JavaScript** code.
> Related: [[DSA(NeelPatel)/JS for DSA|JS for DSA]] · [[DSA(NeelPatel)/Time&Space_Complexity|Time & Space Complexity]] · [[DSA(NeelPatel)/Loops/TimeSheet|Loops TimeSheet]]

---

## 1. All Loops & Iterators in JavaScript

### 1.1 Classic `for` Loop
Use when you know the number of iterations or need the index (forward, backward, or stepped).

```js
// Forward
for (let i = 0; i < 5; i++) {
  console.log(i); // 0 1 2 3 4
}

// Backward
for (let i = 4; i >= 0; i--) {
  console.log(i); // 4 3 2 1 0
}

// Step of 2
for (let i = 0; i < 10; i += 2) {
  console.log(i); // 0 2 4 6 8
}
```

> [!note] Execution Order
> `init` (runs once) → check `condition` → run body → `update` → re-check `condition`.

---

### 1.2 `while` Loop
Use when the iteration count is unknown beforehand and you stop based on a condition (classic for **Two Pointers**, **Binary Search**, **Linked Lists**, and **Digit Extraction**).

```js
let n = 5;
while (n > 0) {
  console.log(n);
  n--;
}

// DSA Pattern: Two Pointers
let left = 0, right = arr.length - 1;
while (left < right) {
  // compare arr[left] and arr[right]
  left++;
  right--;
}
```

> [!warning] Infinite Loop Trap
> Always verify that the loop condition variables move toward termination on every path (including `continue` branches).

---

### 1.3 `do...while` Loop
Executes the body **at least once**, then evaluates the condition.

```js
let x = 10;
do {
  console.log(x); // prints 10 once even though x < 5 is false
  x++;
} while (x < 5);
```

---

### 1.4 `for...of` Loop (Values)
Works on **iterables** (`Array`, `String`, `Map`, `Set`). Gives the **value** directly and supports `break` / `continue` / `return`.

```js
const nums = [10, 20, 30];
for (const num of nums) console.log(num); // 10 20 30

for (const ch of "hello") console.log(ch); // h e l l o

// Need the index too? Use entries()
for (const [i, val] of nums.entries()) {
  console.log(i, val);
}
```

> [!tip] Best Default in DSA
> Prefer `for...of` whenever you don't need index arithmetic.

---

### 1.5 `for...in` Loop (Keys)
Iterates over enumerable **property keys (as strings)** of an object.

```js
const person = { name: "Ali", age: 20 };
for (const key in person) {
  console.log(key, person[key]); // name Ali, age 20
}
```

> [!warning] Avoid `for...in` on Arrays
> On an array, `for...in` yields indexes as **strings** (`"0"`, `"1"`) and may traverse inherited properties.
> **Memory trick:** `in` = **in**dex/key (objects), `of` = value (iterables).

---

### 1.6 `forEach`
Runs a callback on each element. Always returns `undefined`.

```js
[1, 2, 3].forEach((num, index) => console.log(index, num));
```

> [!warning] DSA Limitation
> You **cannot** `break` or `continue` out of `forEach`, and `return` only exits the callback, not the enclosing function. Use `for` or `for...of` in algorithms that return early.

---

### 1.7 `map` — Transform Every Element
Returns a **new array** of the **same length**.

```js
const nums = [1, 2, 3];
const doubled = nums.map(n => n * 2);           // [2, 4, 6]
const upper = ["ali", "sam"].map(n => n.toUpperCase()); // ["ALI", "SAM"]
```

---

### 1.8 `filter` — Keep Matching Elements
Returns a **new array** containing elements for which the callback returns `true` (length $\le$ input length).

```js
const evens = [1, 2, 3, 4].filter(n => n % 2 === 0); // [2, 4]
```

---

### 1.9 `reduce` — Collapse Into One Value
Accumulates all elements into a single output (number, object, array, `Map`, etc.). **Always pass the initial value.**

```js
const sum = [1, 2, 3, 4].reduce((acc, n) => acc + n, 0); // 10
```

| Step | `acc` | `n` | Returns |
|---|---|---|---|
| 1 | `0` | `1` | `1` |
| 2 | `1` | `2` | `3` |
| 3 | `3` | `3` | `6` |
| 4 | `6` | `4` | `10` |

Building a frequency object with `reduce`:
```js
const freq = ["a", "b", "a"].reduce((acc, ch) => {
  acc[ch] = (acc[ch] ?? 0) + 1;
  return acc;
}, {}); // { a: 2, b: 1 }
```

---

### 1.10 Other Useful Array Iterators

```js
[1, 2, 3].some(n => n > 2);      // true  (at least one passes)
[1, 2, 3].every(n => n > 0);     // true  (all pass)
[1, 2, 3].find(n => n > 1);      // 2     (first matching element)
[1, 2, 3].findIndex(n => n > 1); // 1     (index of first match)
[1, 2, 3].includes(2);           // true
```

---

### 1.11 `break`, `continue`, and Labels

```js
for (let i = 0; i < 10; i++) {
  if (i === 3) continue; // skip current iteration
  if (i === 6) break;    // exit loop completely
  console.log(i);        // 0 1 2 4 5
}

// Break out of nested loops using a label
outer: for (let i = 0; i < 3; i++) {
  for (let j = 0; j < 3; j++) {
    if (i === 1 && j === 1) break outer;
    console.log(i, j);
  }
}
```

---

### 1.12 Nested Loops & Comparison Table
In nested loops, the inner loop runs completely for each iteration of the outer loop — the classic source of $O(n^2)$ time complexity.

| Construct | Best For | Can `break` / `continue`? | Return Value |
|---|---|---|---|
| `for` | Index control, counting, DP, grids | Yes | None |
| `while` | Unknown count, two pointers, binary search | Yes | None |
| `do...while` | Must execute at least once | Yes | None |
| `for...of` | Values of arrays, strings, `Map`, `Set` | Yes | None |
| `for...in` | Keys of plain objects | Yes | None |
| `forEach` | Simple side effects (no early exit) | No | `undefined` |
| `map` | 1-to-1 transformation | No | New array |
| `filter` | Selecting subset of elements | No | New array |
| `reduce` | Aggregating into one value/structure | No | Single value |

---

## 2. Basic Practice — Part A: Star & Number Patterns (Nested Loops)

> [!tip] Pattern Rule of Thumb
> - **Outer loop (`i`)** = rows.
> - **Inner loop (`j`)** = columns / characters in that row.
> - Always find the formula connecting row `i` (and total rows `n`) to spaces and printed symbols.

---

### A1. Right Triangle

```text
*
**
***
****
*****
```

**Pseudocode:**
```text
FOR i FROM 1 TO n:
  INITIALIZE row = ""
  FOR j FROM 1 TO i:
    APPEND "*" TO row
  PRINT row
```

**JavaScript Solution:**
```js fold
function rightTriangle(n = 5) {
  for (let i = 1; i <= n; i++) {
    let row = "";
    for (let j = 1; j <= i; j++) {
      row += "*";
    }
    console.log(row);
  }
}
// Time: O(n²), Space: O(n) for row string
```

---

### A2. Inverted Triangle

```text
*****
****
***
**
*
```

**Pseudocode:**
```text
FOR i FROM n DOWN TO 1:
  INITIALIZE row = ""
  FOR j FROM 1 TO i:
    APPEND "*" TO row
  PRINT row
```

**JavaScript Solution:**
```js fold
function invertedTriangle(n = 5) {
  for (let i = n; i >= 1; i--) {
    let row = "";
    for (let j = 1; j <= i; j++) {
      row += "*";
    }
    console.log(row);
  }
}
// Time: O(n²), Space: O(n)
```

---

### A3. Centered Pyramid

```text
    *
   ***
  *****
 *******
*********
```

**Pseudocode:**
```text
FOR i FROM 1 TO n:
  spacesCount = n - i
  starsCount  = 2 * i - 1
  PRINT (spacesCount spaces) + (starsCount stars)
```

**JavaScript Solution:**
```js fold
function pyramid(n = 5) {
  for (let i = 1; i <= n; i++) {
    let row = "";
    for (let s = 1; s <= n - i; s++) row += " ";
    for (let k = 1; k <= 2 * i - 1; k++) row += "*";
    console.log(row);
  }
}
// Short JS version using repeat():
// console.log(" ".repeat(n - i) + "*".repeat(2 * i - 1));
// Time: O(n²), Space: O(n)
```

---

### A4. Number Triangle

```text
1
12
123
1234
12345
```

**Pseudocode:**
```text
FOR i FROM 1 TO n:
  INITIALIZE row = ""
  FOR j FROM 1 TO i:
    APPEND j TO row
  PRINT row
```

**JavaScript Solution:**
```js fold
function numberTriangle(n = 5) {
  for (let i = 1; i <= n; i++) {
    let row = "";
    for (let j = 1; j <= i; j++) {
      row += j;
    }
    console.log(row);
  }
}
// Time: O(n²), Space: O(n)
```

---

### A5. Repeated Number Triangle

```text
1
22
333
4444
```

**Pseudocode:**
```text
FOR i FROM 1 TO n:
  INITIALIZE row = ""
  FOR j FROM 1 TO i:
    APPEND i TO row
  PRINT row
```

**JavaScript Solution:**
```js fold
function repeatedNumberTriangle(n = 4) {
  for (let i = 1; i <= n; i++) {
    let row = "";
    for (let j = 1; j <= i; j++) {
      row += i;
    }
    console.log(row);
  }
}
// Time: O(n²), Space: O(n)
```

---

### A6. Hollow Square

```text
*****
*   *
*   *
*   *
*****
```

**Pseudocode:**
```text
FOR i FROM 1 TO n:
  INITIALIZE row = ""
  FOR j FROM 1 TO n:
    IF i == 1 OR i == n OR j == 1 OR j == n:
      APPEND "*" TO row
    ELSE:
      APPEND " " TO row
  PRINT row
```

**JavaScript Solution:**
```js fold
function hollowSquare(n = 5) {
  for (let i = 1; i <= n; i++) {
    let row = "";
    for (let j = 1; j <= n; j++) {
      if (i === 1 || i === n || j === 1 || j === n) {
        row += "*";
      } else {
        row += " ";
      }
    }
    console.log(row);
  }
}
// Time: O(n²), Space: O(n)
```

---

### A7. Diamond (Pyramid + Inverted Pyramid)

```text
    *
   ***
  *****
 *******
*********
 *******
  *****
   ***
    *
```

**Pseudocode:**
```text
// Top half (including middle row)
FOR i FROM 1 TO n:
  PRINT (n - i) spaces + (2 * i - 1) stars
// Bottom half
FOR i FROM n - 1 DOWN TO 1:
  PRINT (n - i) spaces + (2 * i - 1) stars
```

**JavaScript Solution:**
```js fold
function diamond(n = 5) {
  for (let i = 1; i <= n; i++) {
    console.log(" ".repeat(n - i) + "*".repeat(2 * i - 1));
  }
  for (let i = n - 1; i >= 1; i--) {
    console.log(" ".repeat(n - i) + "*".repeat(2 * i - 1));
  }
}
// Time: O(n²), Space: O(n)
```

---

### A8. Floyd's Triangle

```text
1
2 3
4 5 6
7 8 9 10
```

**Pseudocode:**
```text
SET num = 1
FOR i FROM 1 TO n:
  INITIALIZE row = []
  FOR j FROM 1 TO i:
    APPEND num TO row
    INCREMENT num
  PRINT row joined by " "
```

**JavaScript Solution:**
```js fold
function floydsTriangle(n = 4) {
  let num = 1;
  for (let i = 1; i <= n; i++) {
    const row = [];
    for (let j = 1; j <= i; j++) {
      row.push(num++);
    }
    console.log(row.join(" "));
  }
}
// Time: O(n²), Space: O(n)
```

---

### A9. Pascal's Triangle (LeetCode 118)
- Link: [Pascal's Triangle — LeetCode 118](https://leetcode.com/problems/pascals-triangle/description/)

```text
[1]
[1, 1]
[1, 2, 1]
[1, 3, 3, 1]
[1, 4, 6, 4, 1]
```

**Pseudocode:**
```text
INITIALIZE triangle = []
FOR r FROM 0 TO numRows - 1:
  CREATE row of size (r + 1) filled with 1
  FOR c FROM 1 TO r - 1:
    row[c] = triangle[r - 1][c - 1] + triangle[r - 1][c]
  APPEND row TO triangle
RETURN triangle
```

**JavaScript Solution:**
```js fold
function generatePascalsTriangle(numRows) {
  const triangle = [];
  for (let r = 0; r < numRows; r++) {
    const row = new Array(r + 1).fill(1);
    for (let c = 1; c < r; c++) {
      row[c] = triangle[r - 1][c - 1] + triangle[r - 1][c];
    }
    triangle.push(row);
  }
  return triangle;
}
// Time: O(numRows²), Space: O(numRows²) for output
```

---

## 3. Basic Practice — Part B: Core Loop Problems (1–12)

### B1. Print Numbers `1` to `100`

**Pseudocode:**
```text
FOR i FROM 1 TO 100:
  PRINT i
```

**JavaScript Solution:**
```js fold
function printOneToHundred() {
  for (let i = 1; i <= 100; i++) {
    console.log(i);
  }
}
// Time: O(n), Space: O(1)
```

---

### B2. Sum of Numbers from `1` to `n`

**Pseudocode:**
```text
SET sum = 0
FOR i FROM 1 TO n:
  sum = sum + i
RETURN sum
// O(1) math formula: n * (n + 1) / 2
```

**JavaScript Solution:**
```js fold
function sumToN(n) {
  let sum = 0;
  for (let i = 1; i <= n; i++) {
    sum += i;
  }
  return sum;
}
// Time: O(n), Space: O(1)  |  Math formula: O(1)
```

---

### B3. Print Even Numbers from `1` to `50`

**Pseudocode:**
```text
FOR i FROM 2 TO 50 STEP 2:
  PRINT i
```

**JavaScript Solution:**
```js fold
function printEvens() {
  for (let i = 2; i <= 50; i += 2) {
    console.log(i);
  }
}
// Time: O(n), Space: O(1)
```

---

### B4. Multiplication Table of Any Number `num`

**Pseudocode:**
```text
FOR i FROM 1 TO 10:
  PRINT num, "x", i, "=", num * i
```

**JavaScript Solution:**
```js fold
function multiplicationTable(num, upTo = 10) {
  for (let i = 1; i <= upTo; i++) {
    console.log(`${num} x ${i} = ${num * i}`);
  }
}
// Time: O(upTo), Space: O(1)
```

---

### B5. Factorial of `n`

**Pseudocode:**
```text
IF n < 0: RETURN null
SET res = 1
FOR i FROM 2 TO n:
  res = res * i
RETURN res
```

**JavaScript Solution:**
```js fold
function factorial(n) {
  if (n < 0) return null;
  let res = 1;
  for (let i = 2; i <= n; i++) {
    res *= i;
  }
  return res;
}
// Time: O(n), Space: O(1)
```

---

### B6. Reverse a String Using a Loop

**Pseudocode:**
```text
INITIALIZE chars = []
FOR i FROM s.length - 1 DOWN TO 0:
  APPEND s[i] TO chars
RETURN chars joined as string
```

**JavaScript Solution:**
```js fold
function reverseString(s) {
  const chars = [];
  for (let i = s.length - 1; i >= 0; i--) {
    chars.push(s[i]);
  }
  return chars.join("");
}
// Time: O(n), Space: O(n)
```

---

### B7. Count Vowels in a String

**Pseudocode:**
```text
CREATE vowels = Set {'a', 'e', 'i', 'o', 'u'}
SET count = 0
FOR EACH ch IN lowercase(s):
  IF ch IN vowels:
    INCREMENT count
RETURN count
```

**JavaScript Solution:**
```js fold
function countVowels(s) {
  const vowels = new Set(["a", "e", "i", "o", "u"]);
  let count = 0;
  for (const ch of s.toLowerCase()) {
    if (vowels.has(ch)) count++;
  }
  return count;
}
// Time: O(n), Space: O(1)
```

---

### B8. Check If a Number Is Prime

**Pseudocode:**
```text
IF n <= 1: RETURN false
IF n == 2: RETURN true
IF n MOD 2 == 0: RETURN false
FOR d FROM 3 TO floor(sqrt(n)) STEP 2:
  IF n MOD d == 0: RETURN false
RETURN true
```

**JavaScript Solution:**
```js fold
function isPrime(n) {
  if (n <= 1) return false;
  if (n === 2) return true;
  if (n % 2 === 0) return false;

  for (let d = 3; d * d <= n; d += 2) {
    if (n % d === 0) return false;
  }
  return true;
}
// Time: O(√n), Space: O(1)
```

---

### B9. FizzBuzz (1 to `n` / LeetCode 412)
- Link: [Fizz Buzz — LeetCode 412](https://leetcode.com/problems/fizz-buzz/description/)

**Pseudocode:**
```text
INITIALIZE result = []
FOR i FROM 1 TO n:
  IF i MOD 15 == 0: APPEND "FizzBuzz"
  ELSE IF i MOD 3 == 0: APPEND "Fizz"
  ELSE IF i MOD 5 == 0: APPEND "Buzz"
  ELSE: APPEND string(i)
RETURN result
```

**JavaScript Solution:**
```js fold
function fizzBuzz(n = 100) {
  const result = [];
  for (let i = 1; i <= n; i++) {
    if (i % 15 === 0) result.push("FizzBuzz");
    else if (i % 3 === 0) result.push("Fizz");
    else if (i % 5 === 0) result.push("Buzz");
    else result.push(String(i));
  }
  return result;
}
// Time: O(n), Space: O(n) for output
```

---

### B10. Fibonacci Up to `n` Terms (and LeetCode 509)
- Link: [Fibonacci Number — LeetCode 509](https://leetcode.com/problems/fibonacci-number/description/)

**Pseudocode:**
```text
IF n <= 0: RETURN []
SET a = 0, b = 1
INITIALIZE seq = []
FOR i FROM 0 TO n - 1:
  APPEND a TO seq
  next = a + b
  a = b
  b = next
RETURN seq
```

**JavaScript Solution:**
```js fold
function fibonacciTerms(n) {
  if (n <= 0) return [];
  const seq = [];
  let a = 0, b = 1;
  for (let i = 0; i < n; i++) {
    seq.push(a);
    [a, b] = [b, a + b];
  }
  return seq;
}
// Time: O(n), Space: O(n) for sequence (O(1) if returning only the nth value)
```

---

### B11. Sum of Digits of a Number
- Related: [Subtract the Product and Sum of Digits — LeetCode 1281](https://leetcode.com/problems/subtract-the-product-and-sum-of-digits-of-an-integer/description/)

**Pseudocode:**
```text
SET num = abs(n), sum = 0
WHILE num > 0:
  sum = sum + (num MOD 10)
  num = floor(num / 10)
RETURN sum
```

**JavaScript Solution:**
```js fold
function sumOfDigits(n) {
  let num = Math.abs(n);
  let sum = 0;
  while (num > 0) {
    sum += num % 10;
    num = Math.floor(num / 10);
  }
  return sum;
}
// Time: O(log₁₀ n), Space: O(1)
```

---

### B12. Check If a String Is a Palindrome (Two Pointers)
- Related: [Valid Palindrome — LeetCode 125](https://leetcode.com/problems/valid-palindrome/description/)

**Pseudocode:**
```text
SET left = 0, right = s.length - 1
WHILE left < right:
  IF s[left] != s[right]:
    RETURN false
  INCREMENT left
  DECREMENT right
RETURN true
```

**JavaScript Solution:**
```js fold
function isPalindrome(s) {
  let left = 0, right = s.length - 1;
  while (left < right) {
    if (s[left] !== s[right]) return false;
    left++;
    right--;
  }
  return true;
}
// Time: O(n), Space: O(1)
```

---

## 4. Core Practice — Part C: Array Method Drills (1–10)

Given `const nums = [5, 2, 8, 1, 9, 3];`:

### C1–C5. `map`, `filter`, and `reduce` Drills

**Pseudocode:**
```text
1. squared      = map each x -> x * x
2. gtFour       = filter each x where x > 4
3. total        = reduce starting at 0, acc + x
4. maximum      = reduce starting at -Infinity, max(acc, x)
5. evenSquares  = filter x where x MOD 2 == 0, then map x -> x * x
```

**JavaScript Solutions:**
```js fold
const nums = [5, 2, 8, 1, 9, 3];

// 1. Square every number
const squared = nums.map(n => n * n); // [25, 4, 64, 1, 81, 9]

// 2. Keep numbers > 4
const gtFour = nums.filter(n => n > 4); // [5, 8, 9]

// 3. Sum using reduce
const total = nums.reduce((acc, n) => acc + n, 0); // 28

// 4. Max using reduce
const maximum = nums.reduce((acc, n) => (n > acc ? n : acc), -Infinity); // 9

// 5. Filter evens then square
const evenSquares = nums
  .filter(n => n % 2 === 0)
  .map(n => n * n); // [4, 64]
```

---

### C6. Character Frequency in `'mississippi'` Using `reduce`

**Pseudocode:**
```text
SPLIT 'mississippi' into chars
REDUCE starting with {}:
  acc[ch] = (acc[ch] OR 0) + 1
  RETURN acc
```

**JavaScript Solution:**
```js fold
const charFreq = [..."mississippi"].reduce((acc, ch) => {
  acc[ch] = (acc[ch] ?? 0) + 1;
  return acc;
}, {});
// { m: 1, i: 4, s: 4, p: 2 }
```

---

### C7. Smallest Number with `for...of` (Without `Math.min`)

**Pseudocode:**
```text
IF nums is empty: RETURN undefined
SET minVal = Infinity
FOR EACH n IN nums:
  IF n < minVal:
    minVal = n
RETURN minVal
```

**JavaScript Solution:**
```js fold
function findMin(nums) {
  if (nums.length === 0) return undefined;
  let minVal = Infinity;
  for (const n of nums) {
    if (n < minVal) minVal = n;
  }
  return minVal;
}
// findMin([5, 2, 8, 1, 9, 3]) -> 1
// Time: O(n), Space: O(1)
```

---

### C8. Print All Keys & Values Using `for...in`

**Pseudocode:**
```text
FOR EACH key IN obj:
  PRINT key, obj[key]
```

**JavaScript Solution:**
```js fold
const sample = { a: 1, b: 2, c: 3 };
for (const key in sample) {
  if (Object.hasOwn(sample, key)) {
    console.log(key, sample[key]);
  }
}
```

---

### C9. Check If Any / All Numbers Are Positive (`some` / `every`)

**Pseudocode:**
```text
anyPositive = some(n > 0)
allPositive = every(n > 0)
```

**JavaScript Solution:**
```js fold
const anyPositive = nums.some(n => n > 0);  // true
const allPositive = nums.every(n => n > 0); // true
```

---

### C10. Flatten `[[1, 2], [3, 4], [5]]` Using `reduce`

**Pseudocode:**
```text
REDUCE matrix starting with []:
  APPEND all items of current subArray into acc
  RETURN acc
```

**JavaScript Solution:**
```js fold
const nested = [[1, 2], [3, 4], [5]];
const flattened = nested.reduce((acc, sub) => {
  acc.push(...sub);
  return acc;
}, []);
// [1, 2, 3, 4, 5]
// Time: O(total elements), Space: O(total elements)
```

---

## 5. Topic-Related LeetCode / Practice Problems

| # | Problem | Source | Difficulty | Pattern | Link |
|---|---|---|---|---|---|
| 1 | Fizz Buzz | LeetCode 412 | Easy | Loop & Modulo | [Link](https://leetcode.com/problems/fizz-buzz/description/) |
| 2 | Fibonacci Number | LeetCode 509 | Easy | Loop / State Variables | [Link](https://leetcode.com/problems/fibonacci-number/description/) |
| 3 | Palindrome Number | LeetCode 9 | Easy | Digit Extraction (`while`) | [Link](https://leetcode.com/problems/palindrome-number/description/) |
| 4 | Reverse String | LeetCode 344 | Easy | Two Pointers (`while`) | [Link](https://leetcode.com/problems/reverse-string/description/) |
| 5 | Valid Palindrome | LeetCode 125 | Easy | Two Pointers (`while`) | [Link](https://leetcode.com/problems/valid-palindrome/description/) |
| 6 | Subtract the Product and Sum of Digits | LeetCode 1281 | Easy | Digit Loop (`% 10`, `/ 10`) | [Link](https://leetcode.com/problems/subtract-the-product-and-sum-of-digits-of-an-integer/description/) |
| 7 | Count Primes | LeetCode 204 | Medium | Nested Loop / Sieve | [Link](https://leetcode.com/problems/count-primes/description/) |
| 8 | Pascal's Triangle | LeetCode 118 | Easy | Nested Loop / DP | [Link](https://leetcode.com/problems/pascals-triangle/description/) |
| 9 | Running Sum of 1d Array | LeetCode 1480 | Easy | Linear Accumulation | [Link](https://leetcode.com/problems/running-sum-of-1d-array/description/) |
| 10 | Richest Customer Wealth | LeetCode 1672 | Easy | Nested Loop / 2D Matrix | [Link](https://leetcode.com/problems/richest-customer-wealth/description/) |
| 11 | Spiral Matrix | LeetCode 54 | Medium | Boundary Loops | [Link](https://leetcode.com/problems/spiral-matrix/description/) |
| 12 | Transpose Matrix | LeetCode 867 | Easy | Nested Loop (2D Grid) | [Link](https://leetcode.com/problems/transpose-matrix/description/) |
