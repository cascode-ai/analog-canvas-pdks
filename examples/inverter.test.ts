// Run beside the pinned SDK's process-reference.test.ts in a disposable checkout.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { importSpiceSources } from "@icm/spice";
import { parseProject, serializeProject } from "@icm/project-protocol";
import { builtInSymbols, createProjectSymbolResolver } from "@icm/symbols";
import { renderDocumentSvg } from "@icm/render-svg";
import { createDesignNetlistExport } from "@icm/netlist";
import { createSimulationFolder } from "@icm/model";
import { prepareFolderExecutionInput } from "@icm/simulation-service";
import { createBrowserNgspiceExecutor } from "./browser-ngspice-executor";
import { inProcessWorker } from "./browser-ngspice.test-support";

const output = process.env.LESSON_OUTPUT!;
const fixtures: {
  master: string;
  circuit: string;
  profileId: string;
  stimulus: string;
  expected: { probe: string; value: number; absoluteTolerance: number }[];
}[] = JSON.parse(readFileSync(join(output, "../verified/lesson.json"), "utf8"));

it("draws, reopens and measures a loaded CMOS inverter", async () => {
  const reference = fixtures.find(({ master }) => master === "lesson_nmos")!;
  const path = join(output, "../verified/inverter.json");
  if (process.env.LESSON_STAGE === "verified") {
    const bytes = new TextEncoder().encode(
      "Inverter\n" + reference.circuit + "\n.end\n",
    );
    const imported = await importSpiceSources(
      [{ path: "inv.sp", bytes }],
      "inv.sp",
    );
    expect(imported.diagnostics.filter((d) => d.severity === "error")).toEqual(
      [],
    );
    writeFileSync(path, serializeProject(imported.project!));
  }
  const design = parseProject(readFileSync(path, "utf8"));
  const top = design.documents.find((d) => d.id === design.topDocumentId)!;
  expect(top.instances.map((i) => i.symbolId).sort()).toEqual([
    "nmos",
    "pmos",
    "resistor",
  ]);
  expect(
    top.instances
      .map((i) => i.importProvenance?.symbolMappingRegistryId)
      .sort(),
  ).toEqual(["lesson-nmos", "lesson-pmos", "lesson-resistor"]);
  const svg = renderDocumentSvg(
    top,
    createProjectSymbolResolver(design, builtInSymbols),
  );
  writeFileSync(join(output, "inverter.svg"), svg);

  const exported = createDesignNetlistExport(design, { groundPin: "global" });
  if (exported.status !== "ready")
    throw Error(JSON.stringify(exported.diagnostics));
  writeFileSync(join(output, "inverter.spi"), exported.file.text);
  console.log(exported.file.text);
  expect(exported.file.text).toMatch(/^X\S+ out input 0 0 lesson_nmos$/im);
  expect(exported.file.text).toMatch(
    /^X\S+ out input rail rail lesson_pmos$/im,
  );
  expect(exported.file.text).toMatch(/^X\S+ out rail lesson_resistor$/im);

  const folder = createSimulationFolder({
    id: "inverter",
    name: "Loaded inverter",
    engine: "ngspice",
    profileId: reference.profileId,
    documentId: top.id,
  });
  folder.input.files.find((f) => f.path === folder.input.entry)!.text =
    'Inverter\n.include "circuit.spice"\n' + reference.stimulus + "\n.end\n";
  const executor = createBrowserNgspiceExecutor(inProcessWorker);
  const prepared = await prepareFolderExecutionInput(
    design,
    folder,
    await executor.capabilities(reference.profileId),
    undefined,
    { environment: { corner: "nominal" } },
  );
  if (!prepared.ok) throw Error(JSON.stringify(prepared.error));
  const { result } = await executor.execute(
    prepared.input,
    crypto.randomUUID(),
  );
  expect(result.outcome, result.log).toEqual({ status: "completed" });
  const op = result.data?.analyses.find((a) => a.analysis === "op");
  const voltage = op?.probes.find((p) => p.name === "v(out)")?.value;
  console.log("v(out)", voltage, "V");

  writeFileSync(join(output, "voltage.txt"), String(voltage));
  const point = reference.expected.find((p) => p.probe === "v(out)")!;
  expect(Math.abs(Number(voltage) - point.value)).toBeLessThanOrEqual(
    point.absoluteTolerance,
  );
}, 60000);
