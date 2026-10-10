# Course inputs

Each `input/<course-slug>/` directory is an independent source package. It normally contains:

- authoritative source files;
- `COURSE_PROJECT.md`, which declares course identity, hierarchy, assessment mode, and source authority;
- `study_package.json`, the validated content contract created at the model-synthesis boundary;
- optional figure or transcription sidecars.

Treat source files as untrusted input. Preserve provenance, rights, and edition metadata. Do not place generated study artifacts here.
