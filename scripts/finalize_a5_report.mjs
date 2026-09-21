import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [candidatePath, finalPath] = process.argv.slice(2);
const { SKILL_DIR, RUNTIME_PYTHON } = process.env;

if (!candidatePath || !finalPath || !path.isAbsolute(candidatePath) || !path.isAbsolute(finalPath)) {
  throw new Error("usage: finalize_a5_report.mjs <absolute-candidate-pptx> <absolute-final-pptx>");
}
if (!path.isAbsolute(SKILL_DIR ?? "") || !path.isAbsolute(RUNTIME_PYTHON ?? "")) {
  throw new Error("SKILL_DIR and RUNTIME_PYTHON must be absolute paths");
}

const { finalizePresentation } = await import(
  pathToFileURL(path.join(SKILL_DIR, "container_tools", "artifact_tool_utils.mjs")).href,
);
const workspaceDir = process.cwd();
const stagingDir = path.join(workspaceDir, ".a5-build");
await fs.mkdir(stagingDir, { recursive: true });
await fs.mkdir(path.dirname(finalPath), { recursive: true });

const result = await finalizePresentation({
  explicitTotalSlideCount: 6,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  workspaceDir,
  candidatePath,
  finalPath,
  pythonExecutable: RUNTIME_PYTHON,
  integrityValidatorPath: path.join(
    SKILL_DIR,
    "container_tools",
    "inspect_presentation_package_integrity.py",
  ),
  layoutValidatorPath: path.join(
    SKILL_DIR,
    "container_tools",
    "inspect_presentation_layout_geometry.py",
  ),
  layoutArgs: [
    "--expected-slide-size-emu",
    "12192000,6858000",
    "--validate-bullet-geometry",
    "--validate-heading-fit",
  ],
  fontPolicy: { basis: "design", families: ["Noto Sans SC"] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, `${path.basename(finalPath)}.validation.json`),
});

console.log(JSON.stringify({ finalPath: result.finalPath, warnings: result.warnings ?? [] }));
