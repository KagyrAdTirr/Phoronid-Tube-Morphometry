# Phoronid Tube Morphometry Pipeline

This repository contains the ImageJ macro and Python scripts used to analyze the morphology of phoronid tubes from two different substrates (silt and sand). The pipeline processes 2D images from two orthogonal views, extracts skeletonized centerlines, calculates 3D curvature and tortuosity, and performs statistical analysis.

## Requirements

Before running the scripts, ensure you have the following installed:

* **ImageJ/Fiji:** (https://fiji.sc/)
* **Python 3.8+**
* Required Python libraries:

```bash
pip install numpy scipy scikit-image networkx pandas matplotlib seaborn
```

## Directory Structure

It is recommended to keep all files (images, scripts, and outputs) in a structured directory:

```text
project_folder/
│
├── 01_Original_Images/       # Put your cropped, calibrated TIFFs here
├── 02_Skeletons/             # Output folder for ImageJ macro
├── 03_Results/               # Output folder for Python scripts
│
├── ImageJ_Macro_Phoronid_Tubes.ijm
├── 1_Calculate_Curvature_and_Tortuosity.py
├── 2_Statistical_Analysis_and_Visualization.py
└── README.md
```

## Step-by-Step Usage

### Step 1: Image Preparation (Manual)

1. Open your raw image in Fiji.
2. Use the `Straight Line` tool to draw a line over your calibration scale.
3. Go to `Analyze > Set Scale` and enter the known distance and units (e.g., mm).
4. Crop the image to remove the scale bar and excess background (`Image > Crop`).
5. Save the image as a `.tif` or `.tiff` file in the `01_Original_Images` folder. Repeat for all images.

### Step 2: Skeletonization (ImageJ)

1. Open Fiji and go to `Plugins > Macros > Edit...`
2. Paste the code from `ImageJ_Macro_Phoronid_Tubes.ijm`.
3. Click `Run`.
4. Select the `01_Original_Images` folder as input and `02_Skeletons` as output.
5. The macro will generate skeleton images (`skeleton_*.tif`) and a `scale_log.csv` file.

### Step 3: 3D Curvature Calculation (Python)

1. Open `1_Calculate_Curvature_and_Tortuosity.py` in a text editor.
2. Update the `SKELETONS_DIR` variable with the absolute path to your `02_Skeletons` folder.
3. Run the script:

```bash
python 1_Calculate_Curvature_and_Tortuosity.py
```

4. This script outputs `curvature_results_3D.csv` containing length, mean curvature, and tortuosity for each specimen.

### Step 4: Statistical Analysis and Visualization (Python)

1. Move the resulting `curvature_results_3D.csv` to the same folder as the script.
2. Open `2_Statistical_Analysis_and_Visualization.py`.
3. Modify the `GROUP_A` and `GROUP_B` lists to match your file naming convention (e.g., `silt_1`, `sand_1`).
4. Run the script:

```bash
python 2_Statistical_Analysis_and_Visualization.py
```

5. The script prints statistical results (Mann-Whitney U, Spearman) to the console and saves a multi-panel Figure (`Figure_Morphometrics_EN.png`).

## License

This code is provided under the MIT License. Please cite the original article if you use this pipeline in your research.
