// Copy beside the pinned SDK's process-reference.test.ts for one Vitest run.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { reviewedExternalDefinitionBinding } from "@icm/devices";
import { createSimulationFolder } from "@icm/model";
import { prepareFolderExecutionInput } from "@icm/simulation-service";
import { createBrowserNgspiceExecutor } from "./browser-ngspice-executor";
import { inProcessWorker } from "./browser-ngspice.test-support";
import { importCircuit } from "./gf180mcu.test-support";

interface Experiment {
  id: string;
  source: string;
  profileId: string;
  section: string;
  stimulus: string;
  temperature: number;
  analysis: string;
  probe: string;
  master: string;
}

const dir = process.env.REPLAY_DIR!;
const experiments: Experiment[] = JSON.parse(
  readFileSync(join(dir, "inputs.json"), "utf8"),
);
const executor = createBrowserNgspiceExecutor(inProcessWorker);

for (const row of experiments) {
  it(
    row.id,
    async () => {
      const project = await importCircuit(row.source.split("\n"));
      const profileId = row.profileId;
      const folder = createSimulationFolder({
        id: "native",
        name: row.id,
        documentId: project.topDocumentId,
        engine: "ngspice",
        profileId,
      });
      const stimulus = [
        row.stimulus,
        ".temp " + row.temperature,
        ".control",
        row.analysis,
        "write out.raw " + row.probe,
        ".endc",
        ".end",
        "",
      ].join("\n");
      folder.input.files.find((f) => f.path === folder.input.entry)!.text =
        'Replay\n.include "circuit.spice"\n' + stimulus;
      const prepared = await prepareFolderExecutionInput(
        project,
        folder,
        await executor.capabilities(profileId),
        undefined,
        row.id === "divider"
          ? undefined
          : { environment: { corner: row.section } },
      );
      if (!prepared.ok) throw Error(JSON.stringify(prepared.error));
      const input = prepared.input;
      const call = input.netlist;
      const { result } = await executor.execute(input, crypto.randomUUID());
      expect(result.outcome, result.log).toEqual({ status: "completed" });
      const evidence: Record<string, unknown> = {
        call,
        analysis: result.data!.analyses[0],
        environment: result.metadata.environment,
        input: row,
        path: "prepared",
        log: result.log,
      };
      const dut = project.documents.flatMap(d=>d.instances).find(i=>i.id.toLowerCase()==="xdut");
      const target = dut?.netlist?.binding;
      if (dut && target?.kind === "external-subcircuit") {
        const definition=project.externalSubcircuitDefinitions.find(d=>d.id===target.definitionId);
        evidence.binding=reviewedExternalDefinitionBinding(definition,dut.symbolId)?.id;
      }
      if (row.master === "ntap1") {
        const swapped = call.replace(/\bntap1\b/i, "ptap1");
        expect(swapped).not.toEqual(call);
        const wrong = await executor.execute(
          { ...input, netlist: swapped },
          crypto.randomUUID(),
        );
        expect(wrong.result.outcome).toEqual({ status: "completed" });
        evidence.negative = {
          call: swapped,
          analysis: wrong.result.data!.analyses[0],
        };
      }
      writeFileSync(join(dir, row.id + ".json"), JSON.stringify(evidence));
    },
    60000,
  );
}
