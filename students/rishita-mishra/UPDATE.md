<!-- New week: copy the newest block, paste it above the old ones, then change its date and points. Keep the old weeks. Start every item with "- ". -->
- Week of: 2026-12-25
- Completed:
  - TRM source and experiments (Mon 21 Dec): Located and confirmed the final version of the TRM streaming code (`trm_stream.cpp`, 1,105 lines) on the KR260. Listed every experiment and comparison run so far (gate kernels, triggers, budgets, detectors, datasets).

  - TRM ablation report (Mon 21 Dec): Wrote an 8-page ablation report with graphs and tables covering the change score (drift vs. motion), region tiling, adaptive threshold, budget control and box shifting.

  - TRM method study (Mon 21 Dec): Traced in the code where the drift and motion scores, the adaptive threshold and the agreement metric are computed, and how regions and the frame reader are set up.

  - TRM paper figures (Tue 22 Dec): Drew paper figures in TikZ: frame processing on the KR260 (threads, FPGA gate, DPU, frames held at each stage), MVP vs. TRM detector scheduling on quiet, medium and crowded scenes, and the hardware mapping of TRM.

  - TRM paper related work (Tue 22 Dec): Built a feature comparison table of TRM against Euphrates, Reducto, Glimpse, a fixed schedule and MVP, the current state of the art.

  - TRM vs. MVP metrics (Wed 23 Dec): Wrote a script to compute the metrics used in the MVP paper: AP50 drop vs. every frame, P99 latency, energy per output, new-object delay and throughput.

  - TRM vs. MVP results on MOT20 with YOLOv3 (Wed 23 Dec): Every-frame AP50 35.0. TRM AP50 drop 0.2 at 25% and 33.5% detector rate, 1.2 at 17.5%; MVP re-implementation 1.9 at 12.6%. P99 latency 105.8 ms → 36.7 ms (65% lower). Energy per frame 876 mJ → 301 mJ (66% saved). New-person delay p90 160 ms vs. 320 ms for MVP.

  - KR260 board run at 20% budget (Thu 24 Dec): Fixed board set-up (reloaded the PL design, copied the MOT20 frames) and ran TRM at a 20% budget. Results: 22.0% detector calls, AP50 drop 0.3, P99 latency 35.9 ms, new-person delay 61 ms mean, 0.7% missed.

  - TRM paper comparison (Thu 24 Dec): Built the table comparing TRM (measured on the board) with the results reported for MVP, and six comparison charts (accuracy loss, agreement, new-person delay, energy and tail latency, worst-case delay). Worst-case new-object delay: 136 ms vs. 235 ms in MVP's setup; 190 ms vs. 295 ms in ours.
- Next week:
  - NA
- Blockers:
  - none
