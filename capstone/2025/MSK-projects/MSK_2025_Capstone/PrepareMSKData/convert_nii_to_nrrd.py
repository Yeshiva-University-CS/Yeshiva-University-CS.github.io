import SimpleITK as sitk
import os
import sys

# This script replaces all NIfTi files in a directory with the NRRD equivalent
# It assumes that the input files are in nnU-Net format and have 1 or 2-digit IDs (like 012)
# It also assumes that the input files start with `lung` or another such 4-letter prefix
# The new names created have IDs that start with 9 (like 912)
# This was so I could easily merge this with MSK's dataset, which was in NRRD format and had overlapping ID numbers (but not in 900s)

# We start with a directory
# We take every nii.gz file in there and replace it with a .nrrd file
# Then we delete it
if len(sys.argv) == 1:
	image_dir = input("Type directory path here: ")
	prefix = input("Type prefix that the files should begin with (like lung or tumor): ")
elif len(sys.argv) == 2:
	image_dir = sys.argv[1]
	prefix = 'tumor'
else:
	image_dir = sys.argv[1]
	prefix = sys.argv[2]

for image_name in os.listdir(image_dir):
	if '.nii.gz' in image_name:
		image_path = os.path.join(image_dir, image_name)
		image = sitk.ReadImage(image_path)
		# We are also changing to IDs starting with 9 while we are here, to make things easier later
		image_id = image_name[6:8]  # Assuming 2-digit, since it's Decathlon data
		# Also, assuming that starts with 'lung' or another 4-letter prefix
		tag_0 = '_0000' if '_0000' in image_name else ''
		new_name = f'{prefix}_9{image_id}{tag_0}.nrrd'  # Hopefully, this works
		new_path = os.path.join(image_dir, new_name)
		sitk.WriteImage(image, new_path)
		os.remove(image_path)
