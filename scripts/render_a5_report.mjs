import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const [inputPath, outputPath] = process.argv.slice(2);
const { SKILL_DIR } = process.env;

if (!inputPath || !outputPath || !path.isAbsolute(inputPath) || !path.isAbsolute(outputPath)) {
  throw new Error("usage: render_a5_report.mjs <absolute-input-json> <absolute-output-pptx>");
}
if (!path.isAbsolute(SKILL_DIR ?? "")) {
  throw new Error("SKILL_DIR must be an absolute path");
}

const { resolvePresentationFont } = await import(
  pathToFileURL(path.join(SKILL_DIR, "container_tools", "artifact_tool_utils.mjs")).href,
);

const artifact = JSON.parse(await fs.readFile(inputPath, "utf8"));
const draft = acceptedDraft(artifact);
const family = resolvePresentationFont({ fontFamily: "Noto Sans SC" });
const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });

for (const [index, page] of draft.pages.entries()) {
  const slide = presentation.slides.add();
  slide.background.fill = "#F7F5F0";
  addText(slide, page.title, { left: 78, top: 58, width: 1124, height: 72 }, 38, true, family, "#17324D");
  addText(slide, page.body, { left: 86, top: 178, width: 1108, height: 298 }, 24, false, family, "#243746");
  const citationText = citationLabel(page.citation_ids, artifact.source_snapshot);
  addText(slide, citationText, { left: 86, top: 524, width: 1108, height: 56 }, 16, false, family, "#516471");
  addText(slide, `第 ${index + 1} 页 / ${draft.pages.length} 页`, { left: 1020, top: 652, width: 174, height: 28 }, 14, false, family, "#516471");
  slide.speakerNotes.textFrame.setText(noteText(page.notes, artifact, citationText));
}

await fs.mkdir(path.dirname(outputPath), { recursive: true });
await (await PresentationFile.exportPptx(presentation)).save(outputPath);

function acceptedDraft(artifact) {
  if (!artifact || typeof artifact !== "object" || artifact.business_status !== "draft_ready") {
    throw new Error("only draft_ready A4 artifacts may be rendered");
  }
  const draft = artifact.draft;
  if (!draft || typeof draft !== "object" || !Array.isArray(draft.pages)) {
    throw new Error("A4 artifact must contain draft.pages");
  }
  if (draft.pages.length < 6 || draft.pages.length > 8) {
    throw new Error("A4 draft must contain 6 to 8 pages");
  }
  for (const page of draft.pages) {
    if (!page || typeof page !== "object" || typeof page.title !== "string" || typeof page.body !== "string") {
      throw new Error("each A4 page requires editable title and body text");
    }
    if (!Array.isArray(page.citation_ids) || !page.citation_ids.every((item) => typeof item === "string")) {
      throw new Error("each A4 page requires citation_ids");
    }
  }
  return draft;
}

function addText(slide, value, position, fontSize, bold, family, color) {
  const box = slide.shapes.add({
    geometry: "textbox",
    position,
    fill: "none",
    line: { fill: "none", width: 0 },
  });
  box.text = value;
  box.text.style = { typeface: family, fontSize, bold, color, autoFit: "shrinkText" };
}

function citationLabel(citationIds, sources) {
  if (citationIds.length === 0) return "本页不新增政策结论。";
  const known = new Set(
    Array.isArray(sources)
      ? sources.filter((source) => source && typeof source.chunk_id === "string").map((source) => source.chunk_id)
      : [],
  );
  if (!citationIds.every((id) => known.has(id))) {
    throw new Error("page citations must be present in the A4 source snapshot");
  }
  return `来源引用：${citationIds.join("、")}`;
}

function noteText(pageNote, artifact, citationText) {
  const synthetic = artifact.synthetic_demo === true ? "联调样例，不构成真实政策结论。" : "";
  return [pageNote, citationText, synthetic].filter(Boolean).join("\n");
}
