// Copy beside the pinned SDK's process-reference.test.ts for one Vitest run.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { createSimulationFolder } from "@icm/model";
import { prepareFolderExecutionInput } from "@icm/simulation-service";
import { createBrowserNgspiceExecutor } from "./browser-ngspice-executor";
import { BROWSER_NGSPICE_PROFILE as sky } from "./browser-ngspice-environment";
import { inProcessWorker, rawInput } from "./browser-ngspice.test-support";
import { importCircuit, exported } from "./gf180mcu.test-support";

interface Experiment {
  id: string;
  source: string;
  profileId: string;
  section: string;
  stimulus: string;
  temperature: number;
  analysis: string;
  probe: string;
  exportOnly: boolean;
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
      let input;
      let call;
      if (row.exportOnly) {
        // The released Profile refuses these devices. Exercise structural
        // export and the actual Worker separately, preserving that refusal.
        if (prepared.ok)
          throw Error("Revisit the Profile scope for " + row.master);
        expect(prepared.error.diagnostics).toContainEqual(
          expect.objectContaining({
            code: "MODEL_SOURCE_PROFILE_CONFLICT",
            message: expect.stringContaining(row.master),
          }),
        );
        call = exported(project)
          .split("\n")
          .filter((s) => /^X/i.test(s))
          .join("\n");
        input = {
          ...rawInput(
            [
              "Replay",
              '.lib "models.lib" ' + row.section,
              "Vreturn VSS 0 0",
              call,
              stimulus,
            ].join("\n"),
          ),
          dependencies: [
            {
              id: sky.models.id,
              sha256: sky.models.contentSha256,
              mountPath: "models.lib",
            },
          ],
        };
      } else {
        if (!prepared.ok) throw Error(JSON.stringify(prepared.error));
        input = prepared.input;
        call = input.netlist;
      }
      const { result } = await executor.execute(input, crypto.randomUUID());
      expect(result.outcome, result.log).toEqual({ status: "completed" });
      const evidence: Record<string, unknown> = {
        call,
        analysis: result.data!.analyses[0],
        environment: result.metadata.environment,
        input: row,
        path: prepared.ok ? "prepared" : "export-only",
        log: result.log,
      };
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
