```dataviewjs
const file = dv.page("DSA(NeelPatel)/Sorting/Questions");
dv.table(
  ["Sr No.", "Question", "Difficulty", "Pattern", "Source", "URL"],
  file.questions.map((q, index) => {
    return [
      index + 1,
      q.question,
      q.difficulty || "",
      q.pattern || "",
      q.source,
      q.url ? `[Link](${q.url})` : "",
    ];
  })
);
```
