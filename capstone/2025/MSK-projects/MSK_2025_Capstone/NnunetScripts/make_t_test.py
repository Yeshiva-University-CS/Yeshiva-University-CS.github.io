import os
import scipy
import pandas as pd

# This script does t-tests on two results, for both dice and jaccard, and writes them to a file

csv_folder_1 = input('Type folder containing csv file (like results): ')
csv_folder_2 = input('Type folder containing second csv file (like results): ')

csv_file_1 = os.path.join(csv_folder_1, 'nnUNetMetrics.csv')
csv_file_2 = os.path.join(csv_folder_2, 'nnUNetMetrics.csv')

result_file = input('Type name of results file: ')

is_paired = input("Type 'p' if paired, leave blank otherwise: ")
test_function = scipy.stats.ttest_rel if is_paired else scipy.stats.ttest_ind

csv_1_df = pd.read_csv(csv_file_1)
csv_2_df = pd.read_csv(csv_file_2)

test_results = test_function(csv_1_df['Dice'], csv_2_df['Dice'])
jaccard_results = test_function(csv_1_df['Jaccard'], csv_2_df['Jaccard'])

with open(result_file, 'w') as f:
	f.write(str(test_results))
	f.write('\n')
	f.write(str(test_results.confidence_interval()))
	f.write('\n')
	f.write(str(jaccard_results))
	f.write('\n')
	f.write(str(jaccard_results.confidence_interval()))
	f.write('\n')

