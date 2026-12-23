# Scope of this edition

This is a curated presentation of the existing design and numerical work, with a reproducible readout of selected evidence. It is not the complete historical working archive.

## Included

The DC1/WM1 aircraft reference and FE1 bench assembly are supplied as STEP exchange geometry in millimetres. The complete bench includes its enclosure; selected panels are hidden only in the inspection render. The later correction candidate is not adopted.

The numerical subset retains original tables and three complete 20 Hz histories. Its Python tool reproduces the headline arithmetic, numerical figures and prescribed linkage geometry from those inputs. The evidence note identifies the exact limits of that reproduction.

The [`simulation`](../simulation/README.md) folder adds airflow, spring and wing bending runs made after the original study, with their inputs, compact results and checks. Raw flow fields are too large to include.

## Not included

Parameter tree construction, the full model building toolchain, the full aerodynamic and structural working history, and physical test data are not part of this edition. No physical test data exist for these reported results. The airflow runs cover repeated full cycles of one rigid wing, but are not fully mesh converged. The data do not establish the airflow of the complete aircraft, achieved motion, electrical efficiency, equal lift performance, hover, endurance or fatigue life.

The bench model shows the normal measurement arrangement, with the sensor and its adapters fitted. The separate severe proof arrangement in the [design story](design-story.md), where a dedicated bypass replaces the sensor and its adapters, is described but not modelled in this edition.

Exchange header description fields were normalised for this edition. The geometry data sections are unchanged from the retained exports. These are derivative exchange files, not byte identical copies of the previous exports. The original source and transformation record are retained separately by the owner. Required rights notices remain in this repository.

The public checks concern this curated edition only. They do not certify an entire historical archive or any independently changed remote repository.
