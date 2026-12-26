# Prompts

Passive templates: an agent runs one only when the operator sends it.

## Develop a premise

```text
Develop a premise with this repo. Read AGENTS.md, then WORKFLOW.md. Work on ONE premise only.

Premise (verbatim; keep my numbering or number in order):
[...]
Intent (form, genre, audience, length; optional): [...]
Must keep / must avoid: [...]
Mode: checkpoint | auto
Depth: standard | deep
Output language: id
Stop at: next decision point
```

## Continue

```text
Continue premises/[id]. Read PREMISE.md, run the next stage up to the nearest decision point. My decision: [...]
```

## Link (operator only)

```text
Link premises [idA] and [idB]. Direction: A→B | B→A | A↔B. Type: semesta-bersama | lanjutan | varian | inspirasi.
Scope (category: item; no wildcards): [...]
Record it in links.md, quoting this instruction and today's date, then run check.py isolation.
```

## Quick start (idea only)

```text
Buat premis [genre] dari ide ini: [ide bebas, atau "usulkan"]. Ikuti AGENTS.md. Satu premis saja; berhenti di titik keputusan.
```

## Keep developing (before K3)

```text
Kembangkan premises/[id]: [ide baru / bagian yang mau diubah]. Jangan ubah Asli. Perbarui Terkini dan berkas terkait, catat keputusan saya, jalankan check.py premise, lalu laporkan apa yang terdampak.
```

## Hand off to wf-story

```text
Serah terima premises/[id]. Setelah K3, jalankan check.py export dan berikan hasilnya untuk saya tempel di wf-story.
```

## Add an event, scene, or mood

```text
Di premises/[id]/KRONOLOGI.md, setelah [kode], tambah: [kejadian/adegan/nuansa]. Beri kode sisipan (mis. A51), jangan ubah kode lama, cek tabrakan dengan bagian lain, lalu commit dan push ke main.
```
