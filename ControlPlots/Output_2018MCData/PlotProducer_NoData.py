import uproot
import hist
from hist import intervals
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import mplhep as hep
from coffea import processor, nanoevents
from coffea.nanoevents.methods import candidate, vector
from coffea import util
from math import pi
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
import vector
import os
import time
import datetime
import csv
import sys
import argparse
import itertools

#Plot style variables defined
hep.style.use(hep.style.CMS)
TABLEAU_COLORS = ['blue','orange','green','red','purple','brown','pink','gray','olive','cyan']

#Control Region dictionary
region_dict = {"All": "NoControlRegion",
			"ZCR": "ZControlRegion",
			"NotZCR": "NoZRegion",
			"TCR": "TopControlRegion",
			"NotTCR": "NotTopControlRegion",
			"TightTCR": "TightTopControlRegion",
			"LooseTCR": "LooseTopControlRegion",
			"FakeCR": "FakeControlRegion",
            "Signal": "SignalRegion",
		}

#Use arguement parser to handle command line arguemetns
parse = argparse.ArgumentParser()
parse.add_argument("-f", "--File", help = "Input coffea file")
parse.add_argument("-n", "--NumberTau", help = "Number of boosted taus in selection")
parse.add_argument("-r", "--ControlRegion", help = "Specify the Control Region")
args = parse.parse_args()

if __name__ == "__main__":
	print("Running on file " + args.File)
	print("With " + args.NumberTau + " Boosted taus required")
	print("Control Region " + args.ControlRegion)

	cutflow_csv_bool = False

	coffea_file = args.File

	n_mass_points = 3 #Number of signal mass points (effects logic of how plots are produced)

	#Dictionaries and arrays with information on plot constrution, naming and samples
	four_tau_hist_list = [
		#	"boostedtau_pt_Trigg","boostedtau_eta_Trigg","boostedtau_phi_Trigg",
		#	"electron_pt_Trigg","electron_eta_Trigg","electron_phi_Trigg",
		#	"muon_pt_Trigg","muon_eta_Trigg","muon_phi_Trigg", #"Leadingmuon_pt_Trigg",#"Leadingmuon_eta_Trigg",
		#	"Jet_pt_Trigg","Jet_eta_Trigg","Jet_phi_Trigg",
		#	"AK8Jet_pt_Trigg","AK8Jet_eta_Trigg","AK8Jet_phi_Trigg","nAK8Jet_Trigg",
		#	"MET","HT","MHT", #, "Mini_Cutflow", "Mini_NMinus1"
		#	"ZMult", "bJetMult",
		#	"LeadingPair_dR", "NextLeadingPair_dR", "FourTauMass",
		#	"LeadingPairCharge","NextleadingPairCharge",
		#	"DBT_Dist",
		#	"MVA_Dist",
		#	"ElectronCount", "MuonCount",
            #"ZMultElec", "ZMultMuon"
			#"DBT_LeadTau", "DBT_SubleadTau", "DBT_ThirdleadTau", "DBT_FourthleadTau"
			#"DBT_LeadTau", "DBT_SubleadTau", "DBT_ThirdleadTau", "DBT_FourthleadTau"
			"DBT_LeadIsoTau", "DBT_SubleadIsoTau", "DBT_ThirdleadIsoTau", "DBT_FourthleadIsoTau"
			]

	#Additional boosted tau distributions to pull based on boosted tau requirements
	add_var = []
#	n_tau = int(args.NumberTau)
#	if (n_tau == 1):
#		print("One Boosted tau required")
#		add_var = ["Leadingboostedtau_pt_Trigg"]
#	if (n_tau == 2):
#		print("Two Boosted taus required")
#		add_var = ["Leadingboostedtau_pt_Trigg", "Subleadingboostedtau_pt_Trigg"]
#	if (n_tau == 3):
#		print("Three Boosted taus required")
#		add_var = ["Leadingboostedtau_pt_Trigg", "Subleadingboostedtau_pt_Trigg","Thirdleadingboostedtau_pt_Trigg"]
#	if (n_tau == 4):
#		print("Four Boosted taus required")
#		add_var = ["Leadingboostedtau_pt_Trigg", "Subleadingboostedtau_pt_Trigg","Thirdleadingboostedtau_pt_Trigg","Fourthleadingboostedtau_pt_Trigg"]

	four_tau_hist_list = add_var + four_tau_hist_list
	
	#background_list_full = [r"$t\bar{t}$", r"Drell-Yan+Jets", "Di-Bosons", "Single Top", "W+Jets", r"$ZZ \rightarrow 4l$"]
	background_list_full = [r"$t\bar{t}$", r"Drell-Yan+Jets", "Di-Bosons", "Single Top", "W+Jets", r"$ZZ \rightarrow 4l$","Signal 2 TeV"]
	background_list_fullQCD = [r"$t\bar{t}$", r"Drell-Yan+Jets", "Di-Bosons", "Single Top", "W+Jets", r"$ZZ \rightarrow 4l$","QCD","Signal 3 TeV"]
	background_list_fullQCD_AllMassPoints = [r"$t\bar{t}$", r"Drell-Yan+Jets", "Di-Bosons", "Single Top", "W+Jets", r"$ZZ \rightarrow 4l$","QCD",r"Signal 1 TeV (4$\tau$)",r"Signal 2 TeV (4$\tau$)",r"Signal 3 TeV (4$\tau$)"]
	background_list_test = [r"$ZZ \rightarrow 4l$"]
	background_list_ttbar_ZZ4l_Signal = [r"$t\bar{t}$", r"$ZZ \rightarrow 4l$", r"Signal 1 TeV (4$\tau$)",r"Signal 2 TeV (4$\tau$)",r"Signal 3 TeV (4$\tau$)"]
	background_list_none = []
	background_list = background_list_ttbar_ZZ4l_Signal
	background_plot_names = {r"$t\bar{t}$" : "_ttbar_", r"$t\bar{t}$ Hadronic" : "_ttbarHadronic_", r"$t\bar{t}$ Semileptonic" : "_ttbarSemilepton_",
			r"$t\bar{t}$ 2L2Nu" : "_ttbar2L2Nu_", r"Drell-Yan+Jets": "_DYJets_", "Di-Bosons" : "_DiBosons_", "Single Top": "_SingleTop_", "QCD" : "_QCD_", 
			"W+Jets" : "_WJets_", r"$ZZ \rightarrow 4l$" : "_ZZ4l_", r"$ZZ \rightarrow 4l$ Test": "_ZZ4lTest_", r"$ZZ \rightarrow 4l$ Control": "_ZZ4lControl_",
			"W+Jets HT 70-100 GeV" : "_WJetsHT70-100_","W+Jets HT 100-200 GeV" : "_WJetsHT100-200_","W+Jets HT 200-400 GeV" : "_WJetsHT200-400_",
			"W+Jets HT 400-600 GeV" : "_WJetsHT400-600_","W+Jets HT 600-800 GeV" : "_WJetsHT600-800_","W+Jets HT 800-1200 GeV" : "_WJetsHT800-1200_",
			"W+Jets HT 1200-2500 GeV" : "_WJetsHT1200-2500_","W+Jets HT 2500-Inf GeV" : "_WJetsHT2500-Inf_"} #For file names
	
	#Background names to samples dictionary
	background_dict = {r"$t\bar{t}$" : ["TTToSemiLeptonic","TTTo2L2Nu","TTToHadronic"], 
			r"$t\bar{t}$ Hadronic" : ["TTToHadronic"], r"$t\bar{t}$ Semileptonic" : ["TTToSemiLeptonic"], r"$t\bar{t}$ 2L2Nu" : ["TTTo2L2Nu"],
			r"Drell-Yan+Jets": ["DYJetsToLL_M-4to50_HT-70to100","DYJetsToLL_M-4to50_HT-100to200","DYJetsToLL_M-4to50_HT-200to400","DYJetsToLL_M-4to50_HT-400to600",
			"DYJetsToLL_M-4to50_HT-600toInf","DYJetsToLL_M-50_HT-70to100","DYJetsToLL_M-50_HT-100to200","DYJetsToLL_M-50_HT-200to400",
			"DYJetsToLL_M-50_HT-400to600","DYJetsToLL_M-50_HT-600to800","DYJetsToLL_M-50_HT-800to1200","DYJetsToLL_M-50_HT-1200to2500","DYJetsToLL_M-50_HT-2500toInf"], 
			#"Di-Bosons": ["WZ2l2q","WZ1l1nu2q","ZZ2l2q", "WZ1l3nu", "VV2l2nu", "WWTo1L1Nu2Q", "WWTo4Q", "ZZTo4Q", "ZZTo2L2Nu", "ZZTo2Nu2Q"], 
			"Di-Bosons": ["WZ2l2q","ZZ2l2q", "WZ1l3nu", "VV2l2nu", "WWTo4Q", "ZZTo4Q", "ZZTo2L2Nu", "ZZTo2Nu2Q"], 
			"Single Top": ["Tbar-tchan","T-tchan","Tbar-tW","T-tW","ST_s-channel_4f_leptonDecays", "ST_s-channel_4f_hadronicDecays"], 
			"W+Jets": ["WJetsToLNu_HT-70To100","WJetsToLNu_HT-100To200","WJetsToLNu_HT-200To400","WJetsToLNu_HT-400To600","WJetsToLNu_HT-600To800","WJetsToLNu_HT-800To1200","WJetsToLNu_HT-1200To2500","WJetsToLNu_HT-2500ToInf"],
			"W+Jets HT 100-200 GeV": ["WJetsToLNu_HT-100To200"],"W+Jets HT 200-400 GeV": ["WJetsToLNu_HT-200To400"],"W+Jets HT 400-600 GeV": ["WJetsToLNu_HT-400To600"],
			"W+Jets HT 600-800 GeV": ["WJetsToLNu_HT-600To800"],"W+Jets HT 800-1200 GeV": ["WJetsToLNu_HT-800To1200"],
			"W+Jets HT 1200-2500 GeV": ["WJetsToLNu_HT-1200To2500"], "W+Jets HT 2500-Inf GeV": ["WJetsToLNu_HT-2500ToInf"],
			r"$ZZ \rightarrow 4l$" : ["ZZ4l"],
			"QCD": ["QCD_HT50to100","QCD_HT100to200","QCD_HT200to300","QCD_HT300to500","QCD_HT500to700","QCD_HT700to1000","QCD_HT1000to1500","QCD_HT1500to2000","QCD_HT2000toInf"],
			r"Signal 2 TeV (4$\tau$)": ["Signal_4Tau_2TeV"],
			r"Signal 3 TeV (4$\tau$)": ["Signal_4Tau_3TeV"],
			r"Signal 1 TeV (4$\tau$)": ["Signal_4Tau_1TeV"],
			r"Signal 2 TeV (2V2$\tau$)": ["Signal_2V2Tau_2TeV"],
			r"Signal 3 TeV (2V2$\tau$)": ["Signal_2V2Tau_3TeV"],
			r"Signal 1 TeV (2V2$\tau$)": ["Signal_2V2Tau_1TeV"],
			r"Signal 2 TeV (4V)": ["Signal_4V_2TeV"],
			r"Signal 3 TeV (4V)": ["Signal_4V_3TeV"],
			r"Signal 1 TeV (4V)": ["Signal_4V_1TeV"],
			r"Signal 2 TeV (All Channels)": ["Signal_4Tau_2TeV","Signal_4V_2TeV","Signal_2V2Tau_2TeV"],
			r"Signal 3 TeV (All Channels)": ["Signal_4Tau_3TeV","Signal_4V_3TeV","Signal_2V2Tau_3TeV"],
			r"Signal 1 TeV (All Channels)": ["Signal_4Tau_1TeV","Signal_4V_1TeV","Signal_2V2Tau_1TeV"],
	}

	all_sample_array = []
	for background in background_list:
		all_sample_array.append(background_dict[background])
	
	#Dictinary with file names
	trigger_name = "BothTriggers"
	four_tau_names = {
		"boostedtau_pt_Trigg": "BoostedTau_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Leadingboostedtau_pt_Trigg": "BoostedTau_Leading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Subleadingboostedtau_pt_Trigg": "BoostedTau_Subleading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion], 
		"Thirdleadingboostedtau_pt_Trigg": "BoostedTau_3rdleading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion], 
		"Fourthleadingboostedtau_pt_Trigg": "BoostedTau_4thleading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion], 
		"boostedtau_eta_Trigg": "BoostedTau_eta_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"boostedtau_phi_Trigg": "BoostedTau_phi_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"boostedtau_iso_Trigg": "BoostedTau_iso_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"electron_pt_Trigg": "Electron_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Leadingelectron_pt_Trigg": "Electron_Leading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"electron_eta_Trigg": "Electron_eta_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"electron_phi_Trigg": "Electron_phi_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"muon_pt_Trigg": "Muon_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Leadingmuon_pt_Trigg": "Muon_Leading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"muon_eta_Trigg": "Muon_eta_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"muon_phi_Trigg": "Muon_phi_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Leadingmuon_eta_Trigg": "Muon_Leading_eta_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Jet_pt_Trigg": "Jet_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"LeadingJet_pt_Trigg": "Jet_Leading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Jet_eta_Trigg": "Jet_eta_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Jet_phi_Trigg": "Jet_phi_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"AK8Jet_pt_Trigg": "AK8Jet_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"LeadingAK8Jet_pt_Trigg": "AK8Jet_Leading_pT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"AK8Jet_eta_Trigg": "AK8Jet_eta_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"AK8Jet_phi_Trigg": "AK8Jet_phi_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "nAK8Jet_Trigg": "nAK8Jets_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"MET": "MET_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"HT": "HT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"MHT": "MHT_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Mini_Cutflow": "Mini_Cutflow_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"Mini_NMinus1": "Mini_NMinus1_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "ZMult": "ZBosonMult_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "bJetMult": "bJetMult_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "LeadingPair_dR": "LeadDiTau_DeltaR_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "NextLeadingPair_dR": "NextLeadDiTau_DeltaR_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "LeadingPairCharge": "LeadDiTau_Charge_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "NextleadingPairCharge": "NextLeadDiTau_Charge_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "FourTauMass": "FourTauMass_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_FullDist": "Raw_DBT_Distribution_Full" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"MVA_FullDist": "Raw_MVA_Distribution_Full" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_Dist": "Raw_DBT_Distribution" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"MVA_Dist": "Raw_MVA_Distribution" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"ElectronCount": "Electron_Count_Distribution" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"MuonCount": "Muon_Count_Distribution" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "ZMultElec": "ZBosonMultFromElectron_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
        "ZMultMuon": "ZBosonMultFromMuon_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_LeadTau": "LeadTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_SubleadTau": "SubleadTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_ThirdleadTau": "ThirdleadTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_FourthleadTau": "FourthleadTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_LeadIsoTau": "LeadIsoTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_SubleadIsoTau": "SubleadIsoTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_ThirdleadIsoTau": "ThirdleadIsoTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
		"DBT_FourthleadIsoTau": "FourthleadIsoTauRawDBTScore_Trigger" + "-" + trigger_name + "_" + region_dict[args.ControlRegion],
	}


	#Import coffea files with histograms
	coffea_input = util.load(coffea_file)

	#Print the abount of data
#	print("=============================================")
#	print("Number of data events after all selections: %d"%(coffea_input["Data_Mu"]["Event_Count"] + coffea_input["Data_HT"]["Event_Count"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of data events after 4tau selection: %d"%(coffea_input["Data_Mu"]["n_4thLeadBoostedTau"] + coffea_input["Data_HT"]["n_4thLeadBoostedTau"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of data events after visable mass selection: %d"%(coffea_input["Data_Mu"]["n_VisMass"] + coffea_input["Data_HT"]["n_VisMass"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of data events after topology selection: %d"%(coffea_input["Data_Mu"]["n_Higgs_dR"] + coffea_input["Data_HT"]["n_Higgs_dR"]))
#	print("=============================================")
#	
#	print("=============================================")
#	print("Number of muon data events after all selections: %d"%(coffea_input["Data_Mu"]["Event_Count"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of Muon data events after 4tau selection: %d"%(coffea_input["Data_Mu"]["n_4thLeadBoostedTau"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of Muon data events after visable mass selection: %d"%(coffea_input["Data_Mu"]["n_VisMass"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of Muon data events after topology selection: %d"%(coffea_input["Data_Mu"]["n_Higgs_dR"]))
#	print("=============================================")
#    
#	print("=============================================")
#	print("Number of JetHT data events after all selections: %d"%(coffea_input["Data_HT"]["Event_Count"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of JetHT data events after 4tau selection: %d"%(coffea_input["Data_HT"]["n_4thLeadBoostedTau"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of JetHT data events after visable mass selection: %d"%(coffea_input["Data_HT"]["n_VisMass"]))
#	print("=============================================")
#	print("=============================================")
#	print("Number of JetHT data events after topology selection: %d"%(coffea_input["Data_HT"]["n_Higgs_dR"]))
#	print("=============================================")

	#print("Number of events prior to selections: %d"%coffea_input["Data_Mu"]["n_Skim"])
	#print("Number of events after Trigger selection: %d"%(coffea_input["Data_Mu"]["n_Trigger"]+coffea_input["Data_HT"]["n_Trigger"]))
	#print("Number of events after Leading Boosted Tau selection: %d"%(coffea_input["Data_Mu"]["n_LeadBoostedTau"]+coffea_input["Data_HT"]["n_LeadBoostedTau"]))
	#print("Number of events after Sub-Leading Boosted Tau selection: %d"%(coffea_input["Data_Mu"]["n_SubLeadBoostedTau"]+coffea_input["Data_HT"]["n_SubLeadBoostedTau"]))
	#print("Number of events after 3rd-Leading Boosted Tau selection: %d"%(coffea_input["Data_Mu"]["n_3rdLeadBoostedTau"]+coffea_input["Data_HT"]["n_3rdLeadBoostedTau"]))
	#print("Number of events after 4th-Leading Boosted Tau selection: %d"%(coffea_input["Data_Mu"]["n_4thLeadBoostedTau"]+coffea_input["Data_HT"]["n_4thLeadBoostedTau"]))
	#print("Number of events after di-tau mass selections: %d"%(coffea_input["Data_Mu"]["n_VisMass"]+coffea_input["Data_HT"]["n_VisMass"]))
	#print("Number of events after di-tau Delta R selection: %d"%(coffea_input["Data_Mu"]["n_Higgs_dR"]+coffea_input["Data_HT"]["n_Higgs_dR"]))

	#Produce csv table
	if (cutflow_csv_bool):
		table_keys = ["Sample","SkimOnly","Trigger", "LeadingBoostedTau","SubleadingBoostedTau","3rdLeadingBoostedTau","4thLeadingBoostedTau","VisMassSelec","Higgs_dR"]
		table_array = []
		var_dict = {
				"SkimOnly": "n_Skim" ,"Trigger" : "n_Trigger", "LeadingBoostedTau": "n_LeadBoostedTau","SubleadingBoostedTau": "n_SubLeadBoostedTau",
				"3rdLeadingBoostedTau": "n_3rdLeadBoostedTau","4thLeadingBoostedTau": "n_4thLeadBoostedTau","VisMassSelec": "n_VisMass","Higgs_dR" : "n_Higgs_dR"
			}
		#table_dict["Sample"] = ["Muon Data Set","HT Data Set", "Both Sets of Data"]
		
		for sample in ["Muon_DataSet","HT_DataSet","Both_DataSets"]:
			table_dict = dict.fromkeys(["Sample","SkimOnly","Trigger", "LeadingBoostedTau","SubleadingBoostedTau","3rdLeadingBoostedTau","4thLeadingBoostedTau","VisMassSelec","Higgs_dR"])
			table_dict["Sample"] = sample
			for key in var_dict.keys():
				if (sample == "Muon_DataSet"):
					table_dict[key] = coffea_input["Data_Mu"][var_dict[key]]
				if (sample == "HT_DataSet"):
					table_dict[key] = coffea_input["Data_HT"][var_dict[key]]
				if (sample == "Both_DataSets"):
					table_dict[key] = coffea_input["Data_Mu"][var_dict[key]] + coffea_input["Data_HT"][var_dict[key]]
			table_array.append(table_dict)

		with open("NanoAOD_UL_Data_Cutflow.csv", "w", newline="") as f:
			w = csv.DictWriter(f,table_keys)
			w.writeheader()
			w.writerows(table_array)


	#Produce N-1 and cutflow plots for data
	#figcut, axcut = plt.subplots()
	#coffea_input["Data_Mu"]["Mini_Cutflow"].plot1d(ax = axcut)
	#plt.savefig("Data_Cutflow_Plot.png")
    
	#figcut, axcut = plt.subplots()
	#coffea_input["Data_Mu"]["Mini_NMinus1"].plot1d(ax = axcut)
	#plt.savefig("Data_NMinus_Plot.png")
	
	#Dictionaries of histograms for background, signal and data
	hist_dict_background = dict.fromkeys(four_tau_hist_list)
	hist_dict_signal = dict.fromkeys(four_tau_hist_list)
	hist_dict_data = dict.fromkeys(four_tau_hist_list)

	#Prdouce histograms from the coffea file
	for hist_name in four_tau_hist_list: #Loop over all histograms
		print("Producing histogram " + hist_name)
		if (hist_name == "DBT_Dist" or hist_name == "MVA_Dist" or "DBT_" in hist_name):
			rebin_val = 5 
		else:
			rebin_val = 1

		temp_hist_dict = dict.fromkeys(background_list) # create dictionary of histograms for each background type
				
		for background_type in background_list: #When combining samples into larger categories need to restore this logic
			background_array = []
			backgrounds = background_dict[background_type]

						
			#Loop over all backgrounds
			MC_Sum = 0
			for background in backgrounds:
				if (hist_name == "boostedtau_pt_Trigg"): #Show the number of events lefter after selections in all backgrounds once
					if (background == "TTToSemiLeptonic"):
						print("Number of events after Trigger selection in data: %f"%coffea_input["Data_Mu"]["Event_Count"])
					MC_Sum += coffea_input[background]["Event_Count"]
					print("Number of events after Trigger selection in %s: %f"%(background,coffea_input[background]["Event_Count"]))

				#Plot the cutflow for each background
				if (hist_name == "cutflow_table"):
					if (background == backgrounds[0]):
						cutflow_hist = coffea_input[background]["cutflow_table"]
					else:
						cutflow_hist += coffea_input[background]["cutflow_table"]
						
					#Plot the weights for each background
					if (background == backgrounds[0]):
						weight_hist = coffea_input[background]["weight_Hist"]
					else:
						weight_hist += coffea_input[background]["weight_Hist"]
					if (background == backgrounds[-1]):
						figweight, axweight = plt.subplots()
						weight_hist.plot1d(ax=axweight)
						plt.title(background_type + " Weight Histogram")
						plt.savefig("SingleBackground" + background_plot_names[background_type] + "Weight")
						plt.close()
						
				if (hist_name != "Electron_tau_dR_Arr" and hist_name != "Muon_tau_dR_Arr"):  #and hist_name != "DBT_Dist" and hist_name != "MVA_Dist"):
					if (background == backgrounds[0]):
						#if ((hist_name == "DBT_Dist" or hist_name == "MVA_Dist") and background == "Signal_3TeV"):
						#	crnt_hist = coffea_input[background][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j]*0.1
						#else:
						crnt_hist = coffea_input[background][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j]
					else:
						#if ((hist_name == "DBT_Dist" or hist_name == "MVA_Dist") and background == "Signal_3TeV"):
						#	crnt_hist = coffea_input[background][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j]*0.1
						#else:
						crnt_hist += coffea_input[background][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j]
					if (background == backgrounds[-1]):
						temp_hist_dict[background_type] = crnt_hist 
					
					#These are for plotting all samples only
					#crnt_hist = coffea_input[background][hist_name][{"region": args.ControlRegion}]
					#temp_hist_dict[background] = crnt_hist #Try to fix stacking bug

				else: #lepton-tau delta R 
					coffea_input[background][hist_name].plot1d(ax=ax2)

			if (hist_name == "boostedtau_pt_Trigg"): #Show the number of events lefter after selections in all backgrounds once
				print("Total number of MC events after Trigger Selection: %f"%MC_Sum)
		#Combine the backgrounds together
		hist_dict_background[hist_name] = hist.Stack.from_dict(temp_hist_dict) #This could be causing the problems 
		
		#Obtain data distributions
		#print("==================Hist %s================"%hist_name)
		#hist_dict_data[hist_name] = coffea_input["Data_Mu"][hist_name][{"region": args.ControlRegion}] #.fill("Data",coffea_input["Data_SingleMuon"][hist_name]) 
		#hist_dict_data[hist_name] += coffea_input["Data_HT"][hist_name][{"region": args.ControlRegion}]
		#hist_dict_data[hist_name] = coffea_input["Data_Mu"][hist_name][{"region": args.ControlRegion}] + coffea_input["Data_HT"][hist_name][{"region": args.ControlRegion}]
		background_stack = hist_dict_background[hist_name] #hist_dict_background[hist_name].stack("background")
		#signal_stack = coffea_input["Signal_2TeV"][hist_name]
		
		#data_stack = hist_dict_data[hist_name] #.stack("data")    
		#signal_array = [signal_stack]
		#data_array = [data_stack] #["Data"]]

		for background in background_list:
			background_array.append(background_stack[background]) #Is this line fucking up your scaling??
			#print("Background: " + background)
			#print("Sum of stacked histogram: %f"%background_stack[background].sum())
		#print(type(coffea_input["Signal_2TeV"][hist_name]))
		
		#MPLHEP ratio plot
		if (hist_name == "Leadingmuon_eta_Trigg"):
			axis_label = r"Leading $\mu$ $\eta$"
		else:
			axis_label = coffea_input["ZZ4l"][hist_name][{"region": args.ControlRegion}].axes[0].label
		
	#	fig, ax_main, ax_comp = hep.comp.data_model(
	#		data_hist = coffea_input["Data_Mu"][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j] + coffea_input["Data_HT"][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j],  
	#		stacked_components = background_array[:len(background_array)-n_mass_points],
	#		stacked_labels = background_list[:len(background_list)-n_mass_points],
	#		stacked_colors = TABLEAU_COLORS[:len(background_list)-n_mass_points],
	#		xlabel = axis_label,
	#		model_uncertainty=True,
	#		comparison = "ratio",
	#		markersize = 20,
	#		flow = "sum",
	#	)
		fig, ax_main = plt.subplots()

		
		#Stupid solution to make the points thicker (draw a copy of the data ontop of the previously produced ratio plot with thicker points)
		#hep.histplot(coffea_input["Data_Mu"][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j] + coffea_input["Data_HT"][hist_name][{"region": args.ControlRegion}][0::rebin_val*1j], ax=ax_main, histtype="errorbar",markersize=20, yerr=True, color = "k") 

		#Add backgrounds
		for i in range(len(background_array) - 3):
			hep.histplot(background_array[i], ax = ax_main, label = background_list[i], color = TABLEAU_COLORS[i], histtype = "fill")
		
		#Add signal
		#color_list = ['cyan', 'red', 'purple']
		color_list = TABLEAU_COLORS[len(background_array):]
		for i_mass in range(n_mass_points):
			indx_val = i_mass + 1
			hep.histplot(background_array[len(background_array)-indx_val], ax=ax_main, color = color_list[i_mass], linewidth = 3.2, label = background_list[len(background_list)-indx_val], histtype = "step")
	    
		xlabel = ax_main.set_xlabel(axis_label)
		#Text, scaling and saving the plot
		ax_main.legend(fontsize = 14)
		ax_main.set_yscale('log')
		hep.yscale_legend(ax_main,soft_fail=True)
		hep.cms.label(data=True, ax = ax_main, text = "2018 Data Preliminary")	
		plt.savefig(four_tau_names[hist_name] + "_" + str(args.NumberTau) + "TauSelec")
		plt.close()


