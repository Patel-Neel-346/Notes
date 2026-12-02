```dataviewjs
const raw = await dv.io.load("DSA(NeelPatel)/HashMap/Questions.md");
const rows = raw
  .split(/\r?\n/)
  .filter(line => /^\|\s*\d+\s*\|/.test(line))
  .map(line =>
    line
      .split("|")
      .slice(1, -1)
      .map(cell => cell.trim())
  );

const solved = rows.filter(r => r[1] === "✅" || /^\[x\]$/i.test(r[1])).length;
dv.paragraph(`**Progress:** ${solved} / ${rows.length} solved`);
dv.table(["Sr No.", "Status", "Question", "Difficulty", "Pattern", "Source", "URL"], rows);
```
