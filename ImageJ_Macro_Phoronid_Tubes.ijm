// =========================================================
// IMAGEJ MACRO FOR PHORONID TUBE PROCESSING
// Description: Batch processes images to generate skeletonized 
// centerlines and records pixel scale and length in a CSV file.
// =========================================================

#@ File (label="Select input folder with prepared TIFF images", style="directory") inputDir
#@ File (label="Select output folder to save skeletons", style="directory") outputDir

// Parameters
blurSigma = 2.0; 
thresholdMethod = "Otsu"; 

scaleLogFile = outputDir + File.separator + "scale_log.csv";

setOption("BlackBackground", true);
list = getFileList(inputDir);
setBatchMode(true); 

// Create CSV file with headers if it does not exist
if (!File.exists(scaleLogFile)) {
    File.saveString("Filename,PixelWidth_mm,RealLength_mm\n", scaleLogFile);
}

for (i = 0; i < list.length; i++) {
    fileName = list[i];
    
    // Process only TIFF files
    if (endsWith(fileName, ".tif") || endsWith(fileName, ".tiff")) {
        
        open(inputDir + File.separator + fileName);
        
        // Extract pixel scale from image metadata
        unit = "";
        pixelWidth = 0;
        pixelHeight = 0;
        getPixelSize(unit, pixelWidth, pixelHeight);

        // Convert pixel width to millimeters based on the unit used in calibration
        if (unit == "um" || unit == "µm") {
            pixelWidth_mm = pixelWidth / 1000.0;
        } else if (unit == "mm") {
            pixelWidth_mm = pixelWidth; 
        } else if (unit == "cm") {
            pixelWidth_mm = pixelWidth * 10.0;
        } else {
            pixelWidth_mm = pixelWidth; // Default if no scale is set
        }
        
        // Image processing pipeline
        run("8-bit");
        run("Invert"); // Invert so dark tubes on light background become white
        run("Gaussian Blur...", "sigma=" + blurSigma);
        
        setAutoThreshold(thresholdMethod + " dark");
        run("Convert to Mask");
        
        // Isolate the main object and remove debris
        run("Analyze Particles...", "size=500-Infinity pixel show=Masks");
        
        // Morphological operations to clean the mask before skeletonization
        run("Close");       // Seal small gaps
        run("Fill Holes");  // Fill the inner lumen
        run("Open");        // Smooth jagged edges
        
        // Extract centerline
        run("Skeletonize");
        
        // Calculate skeleton length based on pixel count
        getStatistics(area, mean, min, max, std, histogram);
        skeletonPixels = area / 255;
        realLength_mm = skeletonPixels * pixelWidth_mm;
        
        // Append data to CSV
        dataString = fileName + "," + pixelWidth_mm + "," + realLength_mm + "\n";
        File.append(dataString, scaleLogFile);
        
        // Save output skeleton
        saveAs("Tiff", outputDir + File.separator + "skeleton_" + fileName);
        close("*");
    }
}

setBatchMode(false);
print("Processing complete! Skeletons and scale_log.csv saved.");