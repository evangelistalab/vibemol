BASE ?= origin/main

JS_CHECK_FILES = \
	agent/web/loader.js \
	agent/web/config.js \
	agent/web/ui.js \
	agent/web/host.js \
	agent/web/tools.js \
	agent/web/link.js \
	agent/web/lasso.js \
	agent/web/source.js \
	agent/web/extensions.js \
	agent/web/identity.js \
	agent/relay/src/auth.js \
	agent/relay/src/index.js \
	agent/relay/src/relay.js \
	agent/relay/src/help.js \
	assets/app/js/asset-urls.js \
	assets/app/js/element-utils.js \
	assets/app/js/periodic-table.js \
	assets/app/js/pubchem.js \
	src/vscode_ext/vibemol/src/extension.js \
	src/vscode_ext/vibemol/src/vmWebview.js \
	src/vscode_ext/vibemol/src/folderFiles.js \
	assets/app/js/parsers.js \
	assets/app/js/rendering.js \
	assets/app/js/interaction.js \
	assets/app/js/ui.js \
	assets/app/js/view-utils.js \
	assets/app/js/calculations-model.js \
	assets/app/js/minao-renderer.js \
	assets/app/js/calculations-panel.js \
	assets/app/js/calculations-picker.js \
	assets/app/js/measurements.js \
	assets/app/js/measurements-panel.js \
	assets/app/js/axis-gizmo.js \
	assets/app/js/edit-utils.js \
	assets/app/js/edit-commands.js \
	assets/app/js/edit-state.js \
	assets/app/js/io-utils.js \
	assets/app/js/fragments.js \
	assets/app/js/structure.js \
	assets/app/js/volume-geometry.js \
	assets/app/js/volume-2c.js \
	assets/app/js/bond-inference.js \
	assets/app/js/hydrogen-bonds.js \
	assets/app/js/bond-geometry.js \
	assets/app/js/auto-hydrogen.js \
	assets/app/js/autoiso.js \
	assets/app/js/depth-peeling.js \
	assets/app/js/cloud-rendering.js \
	assets/app/js/bond-editing.js \
	assets/app/js/edit-ui.js \
	assets/app/js/edit-tool-ui.js \
	assets/app/js/floating-panels.js \
	assets/app/js/workbench-model.js \
	assets/app/js/workbench.js \
	assets/app/js/appearance-looks.js \
	assets/app/js/appearance-model.js \
	assets/app/js/appearance-editor.js \
	assets/app/js/looks-ui.js \
	assets/app/js/style-studio.js \
	assets/app/js/properties-inspector.js \
	docs/experiments/style-lab/compare.js \
	assets/app/js/edit-placement.js \
	assets/app/js/edit-tools.js \
	assets/app/js/edit-gizmos.js \
	assets/app/js/edit-transform.js \
	assets/app/js/edit-gestures.js \
	assets/app/js/edit-halo.js \
	assets/app/js/preset.js \
	assets/app/js/structure-transport.js \
	assets/app/js/scene-graph.js \
	assets/app/js/scene-sources.js \
	assets/app/js/scene-export.js \
	assets/app/js/figure-composer.js \
	assets/app/js/figure-renderer.js \
	assets/app/js/figure-panel.js \
	assets/app/js/scene-outliner.js \
	assets/app/js/arithmetic-grid.js \
	assets/app/js/arithmetic-worker.js \
	assets/app/js/arithmetic-runner.js \
	assets/app/js/arithmetic-layers.js \
	assets/app/js/grid-store.js \
	assets/app/js/results-format.js \
	assets/app/js/session-format.js \
	assets/app/js/session.js \
	assets/app/js/session-recovery.js \
	assets/app/js/file-loader.js \
	assets/app/js/trajectory-clock.js \
	assets/app/js/trajectory-playback.js \
	assets/app/js/vibration.js \
	assets/app/js/symmetry-panel.js \
	assets/app/js/trajectory-ui.js \
	assets/app/js/app.js

JS_CHECK_FILES += assets/app/js/qa-characterize.js assets/app/js/command-registry.js assets/app/js/commands.js assets/app/js/embed-bridge.js

.PHONY: census census-full check version-assets test-unit test-e2e test

version-assets:
	python3 tools/sync_asset_versions.py

census:
	node tools/census/command_census.cjs

census-full:
	node tools/census/command_census.cjs --full

check:
	python3 tools/generate_checkpoint_docs.py --check
	python3 tools/check_unreachable.py
	node --check tools/audit-edit-api.cjs
	node --check tools/audit-forte2.cjs
	node --check tests/unit/edit-api-audit.test.cjs
	python3 -m py_compile tests/e2e/edit_api.py
	python3 -m py_compile tests/e2e/edit_testing_adapters.py tools/diagnostics/testing_selection_validation.py
	node --check tests/e2e/scientific_buffers.js
	node --check tests/e2e/measurement_connection_widths.js
	python3 -m py_compile tests/e2e/scientific_buffers.py
	node --check api/figure-runner.mjs
	node --check api/figure-browser.mjs
	node --check api/figure-job.mjs
	python3 -m py_compile tests/e2e/figure_runner.py
	node --check tools/audit-capabilities.cjs
	node --check tools/audit-annotation-stores.cjs
	node --check tests/unit/capability-audit.test.cjs
	node --check tests/unit/annotation-store-audit.test.cjs
	python3 tools/sync_asset_versions.py --check
	python3 -m py_compile tools/sync_asset_versions.py tests/e2e/asset_cache.py
	python3 -m py_compile tests/e2e/api_surface_recording.py tests/e2e/cas_default_recording.py
	python3 -m py_compile tests/e2e/characterize.py tests/e2e/browser_suite.py tests/e2e/ci_evidence.py tests/e2e/join_browser_shards.py tests/e2e/join_characterize.py tests/e2e/compare_ci_baselines.py tests/e2e/release_baseline_recording.py tests/e2e/periodic_table.py tests/e2e/style_lab.py
	@set -e; \
	for file in $(JS_CHECK_FILES); do \
		node --check $$file; \
	done
	python3 -m py_compile api/vibemol_client.py tests/e2e/helpers.py tests/e2e/smoke.py tests/e2e/premerge.py tests/e2e/sessions.py tests/e2e/looks.py tests/e2e/surface_schemes.py tests/e2e/look_tiles.py tests/e2e/look_references.py tests/e2e/appearance_autosave.py tests/e2e/appearance_registry.py tools/diagnostics/autosave_census.py tests/e2e/surface_shadows.py tests/e2e/camera_depth.py tests/e2e/edit_picking.py tests/e2e/mode_consistency.py tests/e2e/style_studio.py tests/e2e/appearance_scopes.py tests/e2e/appearance_controls.py tests/e2e/properties_inspector.py tests/e2e/properties_disclosures.py tests/e2e/floating_panels.py tests/e2e/workbench.py tests/e2e/workbench_release.py tests/e2e/workbench_consistency.py tests/e2e/workbench_bar.py tests/e2e/build_panel.py tests/e2e/edit_tool.py tests/e2e/build_bonds.py tests/e2e/build_orbit.py tests/e2e/transform_selection.py tests/e2e/symmetry_panel.py tests/e2e/hydrogen_contacts.py tests/e2e/axis_gizmo.py tests/e2e/measurements.py tests/e2e/calculations.py tests/e2e/ux_review.py tests/e2e/accessibility.py tests/e2e/figure.py tools/render_look_previews.py tools/profile_nacl_edit.py
	python3 -m py_compile tests/e2e/metal_popover.py tests/e2e/retired_edit_cache.py tests/e2e/atomic_identity.py
	python3 -m py_compile tests/e2e/wall_times.py tests/e2e/navigation_diagnostics.py tests/e2e/figure_preview_diagnostics.py tests/e2e/video_export_activation.py tests/e2e/pinned_figure_browser.py
	python3 -m py_compile tests/e2e/navigation_budget.py tests/e2e/navigation_budget_probe.py tools/diagnostics/runner_characterization.py
	python3 -m py_compile tests/e2e/workflow_contract.py tests/e2e/coordinates_region_diagnostic.py
	python3 -m py_compile tests/e2e/escape_contract.py tests/e2e/escape_reproduction.py
	python3 -m py_compile tests/e2e/browser_lifetime.py tests/e2e/surface_collisions.py tests/e2e/surface_overlap_contract.py tools/check-surface-baseline.py
	node --check tests/e2e/surface_collision_probe.js
	python3 -m py_compile tests/e2e/smoke_input_diagnostic.py tools/diagnostics/validate_smoke_input.py tests/e2e/selection_arrival_diagnostic.py tests/e2e/assertion_contract.py tests/e2e/assertion_contract_probe.py
	node --check tests/e2e/smoke_input_probe.js
	node --check tests/e2e/selection_arrival_probe.js
	node --check tests/e2e/assertion_runtime.js
	node --check tests/e2e/stall_diagnostics.js
	node --check tools/diagnostics/instrument_smoke_predicates.cjs
	python3 -m py_compile tools/diagnostics/camera_fit_census.py tools/diagnostics/compare_camera_fit.py
	python3 -m py_compile tests/e2e/paired_controls.py tests/e2e/paired_controls_contract.py
	node --check tests/e2e/paired_controls_probe.js
	git diff --check

test-unit:
	node --test tests/unit/*.test.mjs agent/tests/*.test.mjs
	python3 -m unittest discover -s tests/unit -p 'test_*.py'

test-affected:
	python3 tools/select_browser_suites.py --base "$(BASE)" $(if $(FAILED_REPORT),--failed-report "$(FAILED_REPORT)") $(if $(filter hardware,$(VIBEMOL_LOCAL_GL)),--hardware-gl)

test-e2e:
	python3 tests/e2e/characterize.py
	python3 tools/run_browser_shards_parallel.py

test: check test-unit test-e2e
.PHONY: test-affected
