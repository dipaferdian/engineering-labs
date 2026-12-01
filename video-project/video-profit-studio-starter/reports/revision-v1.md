# Revision 1 · Silent preview visual repair

The v0 visual and story reviews identified pointer tips in gaps in the SpaceX, Tesla, and NASA headings, a missing contract highlight, and an invisible X in the opening SVG. This revision will place heading targets on visible strokes, restore the contract outline and the X, and move the Falcon and NASA labels to clear the title and illustration notice.

The demo remains silent. The original shot and cue timings and narrative content remain in place. Final narrated QA remains **BLOCKED** pending a recording and verified word alignment.

## Verification

- The Python validator passed with the two expected narration warnings. All 14 Python tests and seven Node tests passed.
- The revised MP4 has 750 H.264 frames at 1920×1080 and 30 fps, with a 25-second duration. FFprobe found no audio stream.
- Actual decoded frames show the restored SpaceX title and pointer at 1.800, 2.900, and 3.967 s, the retargeted Tesla pointer at 5.567, 6.700, and 7.833 s, the clear Falcon leader at 10.067, 11.200, and 12.333 s, and the NASA pointer and lowered label at 17.233, 18.267, and 19.300 s.
- The projected contract border gains the gold highlight at 19.167 s, retains it through 19.967 and 20.733 s, and returns to the base border at 20.767 s. The supporting frames are indexed in `reports/qa-evidence/v1/cue_samples.json`.
