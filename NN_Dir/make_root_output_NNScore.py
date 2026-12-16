import uproot
import ROOT
import numpy as np
import pandas as pd
import mplhep as hep
import matplotlib.pyplot as plt
import awkward as ak
import hist
import os

if __name__ == "__main__":
	
	mass_array = ["1","1.5","2","2.5","3"]
	#mass_array = ["1","2","3"]
	#mass_array = ["2"]
	#mass = "2000"
	
	for mass in mass_array:
		data_files = ["Data_HT","Data_Mu"]
		file_mass_str = mass[0]
		if (len(mass) != 1):
			file_mass_str = mass[0] + "p" + mass[2]
		file_dict = {"TTT" : ["TTToSemiLeptonic","TTTo2L2Nu","TTToHadronic","Tbar-tchan","T-tchan","Tbar-tW","T-tW"], 
					"VV": ["ZZTo2L2Nu","ZZTo2Nu2Q","VV2l2nu","ZZTo4Q" ,"WWTo1L1Nu2Q","WWTo4Q","WZ1l3nu","ZZ2l2q","WZ2l2q","WZ1l1nu2q"], "ZZ" : ["ZZ4l"],
					"DY": ["DYJetsToLL_M-4to50_HT-70to100","DYJetsToLL_M-4to50_HT-100to200","DYJetsToLL_M-4to50_HT-200to400","DYJetsToLL_M-4to50_HT-400to600","DYJetsToLL_M-4to50_HT-600toInf","DYJetsToLL_M-50_HT-70to100","DYJetsToLL_M-50_HT-100to200","DYJetsToLL_M-50_HT-200to400","DYJetsToLL_M-50_HT-400to600","DYJetsToLL_M-50_HT-600to800","DYJetsToLL_M-50_HT-800to1200","DYJetsToLL_M-50_HT-1200to2500","DYJetsToLL_M-50_HT-2500toInf"], 
					"Radion_4Tau_" + mass: ["Signal_4Tau_" + file_mass_str + "TeV"],
					#"Radion_2V2Tau_" + mass: ["Signal_2V2Tau_" + file_mass_str + "TeV"],
					#"Radion_4V_" + mass: ["Signal_4V_" + file_mass_str + "TeV"],
					"data_obs": ["Data_HT","Data_Mu"],
					"WJets": ["WJetsToLNu_HT-70To100","WJetsToLNu_HT-100To200","WJetsToLNu_HT-200To400","WJetsToLNu_HT-400To600","WJetsToLNu_HT-600To800","WJetsToLNu_HT-800To1200","WJetsToLNu_HT-1200To2500","WJetsToLNu_HT-2500ToInf"],
					"QCD": ["QCD_HT50to100","QCD_HT100to200","QCD_HT200to300","QCD_HT300to500","QCD_HT500to700","QCD_HT700to1000","QCD_HT1000to1500","QCD_HT1500to2000","QCD_HT2000toInf"],
				}

		#dir_array = ["TTCR_0jet", "ZCR_0jet", "highPurity_0jet", "lowPurity_0jet", "fakeCR_0jet"] #, "NullCR_0jet"] #ROOT file directories
		#dir_array = ["TTCR_0jet", "ZCR_0jet", "fakeCR_0jet","lowPurity_0jet", "highPurity_0jet"] #, "NullCR_0jet"] #ROOT file directories
		dir_array = ["TTCR_0jet", "ZCR_0jet", "fakeCR_0jet", "signal"] #, "NullCR_0jet"] #ROOT file directoriesS
		#dir_array = ["TTCR_0jet", "ZCR_0jet", "lowPurity_0jet", "highPurity_0jet"] #, "NullCR_0jet"] #ROOT file directories
		#dir_array = ["fakeCR_0jet"] #, "NullCR_0jet"] #ROOT file directories
		#dir_array = ["TTCR_0jet", "ZCR_0jet", "highPurity_0jet", "lowPurity_0jet"] #, "NullCR_0jet"] #ROOT file directories
		#repeat_test_dict = {"TTCR_0jet": [], "ZCR_0jet": [], "highPurity_0jet": [], "lowPurity_0jet": [], "fakeCR_0jet": []}

		num_events_dict = {"TTT" : 0, 
					"DY": 0, 
					"VV": 0, 
					"ZZ" : 0,
					"Radion_4Tau_" + mass: 0,
					"data_obs": 0,
					"WJets": 0,
					"QCD": 0,
				}
		num_signal_dict = {"TTT" : 0, 
					"DY": 0, 
					"VV": 0, 
					"ZZ" : 0,
					"Radion_4Tau_" + mass: 0,
					"data_obs": 0,
					"WJets": 0,
					"QCD": 0,
				}
		for curnt_dir in dir_array:
		#	print(curnt_dir)
			for file_type in file_dict:
				print(file_type)
				#RecoRadion_Hist = hist.Hist.new.Regular(30,0,3000).Double()
				NN_Score_Hist = hist.Hist.new.Regular(10,0,1).Double()
			#	if (curnt_dir == "highPurity_0jet"):
			#		RecoRadion_Hist = hist.Hist.new.Variable([0,500,750,1000,1500,2000,3000]).Double()
			#	else:
			#		RecoRadion_Hist = hist.Hist.new.Variable([0,3000]).Double()
				for file in file_dict[file_type]: #Loop over all files
					#print(file)
					if (os.path.isfile(file + "with_predictions.parquet")):
						input_var_struct = ak.from_parquet(file + "with_predictions.parquet")
					else:
						#print(file)
						continue
					
					#if (file_type == "Radion_4Tau_" + mass and curnt_dir == "TTCR_0jet"):
					if (curnt_dir == "TTCR_0jet"):
						#num_signal_events += ak.num(input_var_struct["RecoRadion_Mass"],axis=0)
						num_events_dict[file_type] += ak.num(input_var_struct["RecoRadion_Mass"],axis=0)
						#print("Number Signal Events:")
						#print(num_signal_events)
					#if (file_type == "Radion_4Tau_" + mass):
					#print(file)
					#input_var_struct["evnt_indx"] = ak.Array([i for i in range(num_signal_events)]) #Index events to ensure no event ends up in the same control region
					input_var_struct["evnt_indx"] = ak.Array([i for i in range(ak.num(input_var_struct["predictions"],axis=0))]) #Index events to ensure no event ends up in the same control region

					#Convert variables of interest into awkward arrays for selection purposes
					if (curnt_dir == "TTCR_0jet"):
						NN_Score = input_var_struct[np.bitwise_and(input_var_struct["numBJet"] >= 1, input_var_struct["ZMult"] < 1)]["predictions"] 
						if (file_type != "data_obs"):
							weight_input = input_var_struct[np.bitwise_and(input_var_struct["numBJet"] >= 1, input_var_struct["ZMult"] < 1)]["weight"]
						s_ttcr = set(ak.to_list(input_var_struct[np.bitwise_and(input_var_struct["numBJet"] >= 1, input_var_struct["ZMult"] < 1)]["evnt_indx"]))
					if (curnt_dir == "ZCR_0jet"):
						NN_Score = input_var_struct[np.bitwise_and(input_var_struct["ZMult"] >= 1, input_var_struct["numBJet"] < 1)]["predictions"]
						if (file_type != "data_obs"):
							weight_input = input_var_struct[np.bitwise_and(input_var_struct["ZMult"] >= 1, input_var_struct["numBJet"] < 1)]["weight"]
						s_zcr = set(ak.to_list(input_var_struct[np.bitwise_and(input_var_struct["ZMult"] >= 1, input_var_struct["numBJet"] < 1)]["evnt_indx"]))
							#s_zcr = set(ak.to_list(input_var_struct[input_var_struct["ZMult"] >= 1]["evnt_indx"]))
					if (curnt_dir == "NullCR_0jet"):
						NN_Score = input_var_struct[np.bitwise_and(input_var_struct["ZMult"] >= 1, input_var_struct["numBJet"] >= 1)]["predictions"]
						if (file_type != "data_obs"):
							weight_input = input_var_struct[np.bitwise_and(input_var_struct["ZMult"] >= 1, input_var_struct["numBJet"] >= 1)]["weight"]
						s_nullcr = set(ak.to_list(input_var_struct[np.bitwise_and(input_var_struct["ZMult"] >= 1, input_var_struct["numBJet"] >= 1)]["evnt_indx"]))
					if (curnt_dir == "fakeCR_0jet"):
						input_var_struct = input_var_struct[np.bitwise_and(input_var_struct["ZMult"] == 0,input_var_struct["numBJet"] == 0)]
						NN_Score = input_var_struct[np.bitwise_or(input_var_struct["H1OS"] != 0, input_var_struct["H2OS"] != 0)]["predictions"] #Select for charged Higgs
						if (file_type != "data_obs"):
							weight_input = input_var_struct[np.bitwise_or(input_var_struct["H1OS"] != 0, input_var_struct["H2OS"] != 0)]["weight"]
						s_fakecr = set(ak.to_list(input_var_struct[np.bitwise_or(input_var_struct["H1OS"] != 0, input_var_struct["H2OS"] != 0)]["evnt_indx"]))
					if (curnt_dir == "signal"):
						input_var_struct = input_var_struct[np.bitwise_and(input_var_struct["ZMult"] == 0,input_var_struct["numBJet"] == 0)]
						NN_Score = input_var_struct[np.bitwise_or(input_var_struct["H1OS"] == 0, input_var_struct["H2OS"] == 0)]["predictions"] #Select for charged Higgs
						if (file_type != "data_obs"):
							weight_input = input_var_struct[np.bitwise_or(input_var_struct["H1OS"] == 0, input_var_struct["H2OS"] == 0)]["weight"]
						s_signal = set(ak.to_list(input_var_struct[np.bitwise_or(input_var_struct["H1OS"] == 0, input_var_struct["H2OS"] == 0)]["evnt_indx"]))

					#Append data to histogram
					if (file_type == "data_obs"):
						#RecoRadion_Hist.fill(reco_rad_mass)
						NN_Score_Hist.fill(NN_Score)
					else:
						weight_non_neg = ak.where(weight_input < 0, 1e-3, weight_input)
						#RecoRadion_Hist.fill(reco_rad_mass,weight=weight_non_neg)
						if ("Radion" in file_type): #This is a temporary stop gap measure to handle the fact that this isn't applied in the processor
							#RecoRadion_Hist.fill(reco_rad_mass,weight=weight_non_neg*2*(0.06)*(0.06)*1000)
						    NN_Score_Hist.fill(NN_Score,weight=weight_non_neg*2*(0.06)*(0.06)*1000)
						else:
						    NN_Score_Hist.fill(NN_Score,weight=weight_non_neg)
							#RecoRadion_Hist.fill(reco_rad_mass,weight=weight_non_neg)
					#if (file_type == "Radion_4Tau_" + mass):
					#num_signal_regions += ak.num(reco_rad_mass,axis=0)
					num_signal_dict[file_type] += ak.num(NN_Score,axis=0)
					#print(RecoRadion_Hist)
				#	print(curnt_dir)
				#	print("num_signal_regions")
				#	print(num_signal_regions)


				#Append histogram to output file
				print("File Storing")
				if not(os.path.isfile("HH4t_new.root")):
					#uproot.create("HH4t_new.root")
					with uproot.recreate("HH4t_new.root") as file:
						#input_dir = uproot.writing.writable.WritableDirectory(curnt_dir,file)
						print(curnt_dir)
						print(file_type)
						if (file_type != "Radion_4Tau_" + mass and mass == "1"):
							print("Writing out Background")
							file[curnt_dir + "/" + file_type] = NN_Score_Hist
							print(NN_Score_Hist)
						if (file_type == "Radion_4Tau_" + mass):
							print("Writing out Signal")
							file[curnt_dir + "/" + file_type] = NN_Score_Hist 
							print(NN_Score_Hist)
						print("Done")

				else:
					with uproot.update("HH4t_new.root") as file:
						#input_dir = uproot.writing.writable.WritableDirectory(curnt_dir,file)
						print(curnt_dir)
						print(file_type)
						if (file_type != "Radion_4Tau_" + mass and mass == "1"):
							print("Writing out Background")
							file[curnt_dir + "/" + file_type] = NN_Score_Hist
							print(NN_Score_Hist)
						if (file_type == "Radion_4Tau_" + mass):
							print("Writing out Signal")
							file[curnt_dir + "/" + file_type] = NN_Score_Hist 
							print(NN_Score_Hist)
						print("Done")
		
		for file_type in file_dict:
			print(file_type)
			#if (num_signal_regions == num_signal_events):
			if (num_signal_dict[file_type] == num_events_dict[file_type]):
				print("Number of events is consistent")
			else:
				print("!!Number of events mismatch!!")
				print("Number of events: %d"%num_events_dict[file_type])
				print("Number of events in all control regions: %d"%num_signal_dict[file_type])

print("Intersection of all sets is: " + str(s_ttcr & s_zcr & s_fakecr & s_signal))
print("ttcr and zcr: " + str(s_ttcr & s_zcr))
print("ttcr and fakecr: " + str(s_ttcr & s_fakecr))
print("zcr and fakecr: " + str(s_zcr & s_fakecr))



