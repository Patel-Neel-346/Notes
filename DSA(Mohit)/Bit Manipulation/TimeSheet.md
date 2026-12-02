```dataviewjs
const page = dv.page("DSA(Mohit)/Bit Manipulation/Questions");
if (!page) {
  dv.paragraph("Indexing Questions.md...");
} else {
  const tasks = page.file.tasks;
  const solved = tasks.where(t => t.completed).length;
  dv.paragraph(`**Progress:** ${solved} / ${tasks.length} solved`);
  dv.taskList(tasks, false);
}
```
