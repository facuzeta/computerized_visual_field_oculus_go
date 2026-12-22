# Computerized visual field for Oculus Go

[Español](README.es.md)

A home visual field test (perimetry) that runs in the browser of an Oculus Go, with a live monitor on your computer. No Meta developer account, unlocking or app install needed: the headset only opens a web page.

> **Not a medical device. Not calibrated, not clinically validated.** It cannot diagnose or rule out anything, and it does not replace a clinic visual field test. A normal result proves nothing. If you notice a change in vision, see a doctor.

**Normal field (simulated)**

![Normal field (simulated)](docs/normal-en.png)

**Defect in the upper temporal area (example test, no personal data)**

![Defect in the upper temporal area (example test, no personal data)](docs/defect-en.png)

*Screening results for a left eye. Green = seen, half orange = seen only at brightest, red = not seen. The triangle marks the blind spot, where not seeing is normal.*

## What it does

- 24-2, 30-2 and 10-2 patterns. Screening (2–4 min per eye) or threshold strategies (about 9 or 12 min).
- The operator sets up the test on the computer; the participant only presses **Start the test**.
- Live monitor: what the participant is being shown, each button press and the partial map.
- The Go has no eye tracker. If the participant says they looked away, the operator annuls that light and the point is measured again.
- Summary by quadrant with its history, and a reliability factor from the check trials.
- History per person, comparison between tests, PDF/JSON/CSV export.
- Dashboard and participant screens in Spanish or English, chosen separately.

## Run it

You need Python 3 and `openssl`, with the computer and the headset on the same Wi-Fi. Developed on macOS; not tested on Linux or Windows.

```
python3 server.py
```

1. On the computer open `http://localhost:8080`.
2. In the headset open the `https://…:8443` address printed by the server. The certificate is self-signed, so the browser shows a warning once: continue.
3. Fill in the next test, press **Send to headset**, and let the participant start.

Spanish voice clips are not included, for licensing reasons. On a Mac, `node tools/voces_macos.mjs` creates them (needs ffmpeg). Texts work without them.

### With Docker

Nothing else to install. On macOS or Linux:

```
./docker.sh
```

It finds your computer's IP, starts the server in the background and prints both addresses. Stop it with `./docker.sh down`. On Windows (not tested), in PowerShell, with your own IP: `$env:VF_IP="192.168.1.20"; docker compose up --build`.

Results are kept in `resultados/`, outside the container. If your IP changes, run `./docker.sh` again. Use the provided `compose.yaml` rather than a plain `docker run -p 8080:8080`, which would expose the results to your network.

## Privacy

Results stay in `resultados/` on your computer and are ignored by git. The monitor is only reachable from that computer. Anyone on your Wi-Fi can open the headset page and see the name of the loaded participant, so use initials or a code. **Never attach real results or medical reports to an issue.**

## Known limits

- The Go's screen is dim: a [2025 review](https://pmc.ncbi.nlm.nih.gov/articles/PMC12449022/) lists 25 cd/m², against about 3183 for a Humphrey perimeter. dB values assume a 100 cd/m² screen and are only nominal.
- Fixation is only checked through the blind spot and what the participant reports.
- Screening counts a point as seen after a single press and uses fairly bright lights, so it misses mild loss and can show a defect smaller than it is.

Most useful contributions: measuring the Go's real luminance, comparisons with clinic perimeters (with consent and anonymised), an open Spanish voice, and testing on other headsets.

## Credits and licence

The test engine is a modified copy of [vf-quest](https://github.com/Ash-Pera/vf-quest) by Ash-Pera. Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE).
