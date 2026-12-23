# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-23

The first release: one agent skill and one Python package that turn a photo, a video, a 2D drawing or a text
description into CAD solids, then check, render and draw them.

### Added

#### Skill and plugin
- `skills/cad-anything/SKILL.md`: a route for each source (one photo, several photos or a video, a 2D drawing, a
  text description), the shared steps, the checks that must pass, the pitfalls met while building the examples, and
  the respect rules.
- Claude Code plugin and marketplace manifests (`.claude-plugin/`), with an icon.

#### Measuring
- `knownsize`: scale from several objects of known size combined, with hold-out checks and outlier rejection, from a
  catalogue of typical sizes (`data/known_sizes.json`), and `check_holdouts` for sizes that another solver produced.
- `camera`, `vps`: camera from vanishing points (sequential RANSAC on line segments), the principal-point row from
  three vanishing points, focal length, and radial distortion from straight lines.
- `grid`: a pegboard or tile grid as a ruler (dot detection, a grid fit per panel, a joint camera solve).
- `sfm`: structure from motion with pycolmap (optional), z-buffered visibility, masks to 3D points, plane fits.
- `fit`: pose fits of a model to an outline (solid silhouettes, hidden regions, a behind-camera guard) and the
  five-star base fit of office chairs from their casters.
- `scripts/segment_sam3.py`: object outlines from text prompts with SAM 3 (optional), downscaling large photos.

#### Building
- `frommask`: solids from outlines (rounded extrusions with holes, lathed parts, bands, standing boxes).
- `library`: furniture, interior fittings, office pieces (task chair, monitor, ring desk, sit-stand desk, pendants,
  ducts, steel windows, whiteboard, floor boards) and plants (including split Monstera leaves).
- Evidence on every part: measured, stated, estimated, typical or guessed.

#### Checking
- `check`: penetrations, floating parts and missing support between parts, with the skipped, allowed and exempted
  objects listed in the report.
- `overlay.edge_agreement`: how closely the model's edges meet the edges of its source images; a median at the cap
  is written ">= 25 (cap)" (`overlay.px_text`).

#### Rendering and drawing
- `render_blender`: Blender Cycles renders and animations (`render_animation`, H.264 through imageio-ffmpeg),
  colours from a light-corrected `colour.Palette` (never photo pixels), finer meshes with CAD normals for large parts.
- `drawing`: A3 drawings of parts with ISO conventions (running dimensions without repeating the overall size,
  diameter callouts outside the views), reproducible from one build to the next (no PDF creation date; the
  title-block date from `SOURCE_DATE_EPOCH` or a fixed date).
- `gadrawing`: general-arrangement drawing sets for large curved assemblies (silhouettes from hidden-line removal,
  sizes from the mesh, sections, tables, annotations that never overlap).
- `parallel.pmap`: parallel builds with per-job timeouts and a cache.

#### Examples
- `examples/open-office`: one photo, 118 objects.
- `examples/tiny-house`: an 8.6 s video, structure from motion on 86 frames.
- `examples/parking-lot`: a text brief, with a reverse-parking video.
- `examples/from-drawing`: a 1919 public-domain shop drawing, rebuilt and redrawn as a CAD drawing (ISO 128 line types).
- `examples/living-room` and `examples/workshop`: secondary examples with their limits stated.

#### Tooling
- `cadanything-doctor` (`python -m cadanything.doctor`): reports required and optional dependencies with fixes.
- Optional extras `render`, `video`, `pdf` (pypdfium2, for PDF sources) and `all`, which holds the other three.
- `evals/`: one case per source type, graded by the package's own checks (`evals/run_checks.py`).
- CI: unit tests on several Python versions, the doctor, the drawing-layout test and the reference eval checks.

[Unreleased]: https://github.com/AitorIriondo/CAD-Anything/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/AitorIriondo/CAD-Anything/releases/tag/v0.1.0
