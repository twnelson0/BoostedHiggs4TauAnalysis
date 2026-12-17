try:
	import awkward as ak
	import uproot
	import hist
	from hist import intervals
	import matplotlib.pyplot as plt
	import numpy as np
	from coffea import processor, nanoevents
	from coffea.nanoevents import NanoEventsFactory, NanoAODSchema, BaseSchema
	from coffea.nanoevents.methods import candidate, vector
	from coffea import util
	from coffea.lumi_tools import LumiMask
	from math import pi
	import numba 
	import pandas as pd
	from matplotlib.backends.backend_pdf import PdfPages
	import vector
	import os
	import time
	import datetime
	from distributed import Client
	from dask_jobqueue import HTCondorCluster
	import csv
	import glob
	import json
	from enum import Enum
	from Corrections import kFactor as kFactor
	#from Corrections import PU_Reweighting as PU_Reweight
	from Corrections.corrections import *
	from Corrections.muons import *
	from Data.data_paths import GOLDEN_JSON
except Exception as err:
	raise ValueError("Import problem! {err}")


#import warnings
#warnings.filterwarnings("error")

#Dan's Code for debugging mysterious error
#os.environ['PATH']="/nfs_scratch/dan/testbin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

#Global Variables
WScaleFactor = 1.21
DYScaleFactor = 1.23
TT_FullLep_BR = 0.1061
TT_SemiLep_BR = 0.4392
TT_Had_BR = 0.4544

#Functions and variables for Luminosity weights
lumi_table_data = {"MC Sample":[], "Luminosity":[], "Cross Section (pb)":[], "Number of Events":[], "Calculated Weight":[]}

#Dictionary of cross sections 
xSection_Dictionary = {"Signal": 1, #Force signal to be scaled to 1 pb
						"TTTo2L2Nu": 87.5595, "TTToSemiLeptonic": 365.2482, "TTToHadronic": 381.0923,
						
						#DiBoson Background
						"ZZ2l2q": 3.676, "WZ2l2q": 6.565, "WZ1l1nu2q": 9.119, "WZ1l3nu": 3.414, "VV2l2nu": 11.09, "WWTo1L1Nu2Q": 51.65, "WWTo4Q": 51.03, "ZZTo4Q": 3.262, "ZZTo2L2Nu": 0.9738, "ZZTo2Nu2Q": 4.545, #"WZ3l1nu.root" : 27.57,
						
						#ZZ->4l
						"ZZ4l": 1.325,
						
						"Tbar-tchan": 80.0, "T-tchan": 134.2, "Tbar-tW": 39.65, "T-tW": 39.65, "ST_s-channel_4f_leptonDecays": 3.588, "ST_s-channel_4f_hadronicDecays": 7.485,
						#Drell-Yan Jets
						"DYJetsToLL_M-4to50_HT-70to100": 314.8,
						"DYJetsToLL_M-4to50_HT-100to200": 190.6,
						"DYJetsToLL_M-4to50_HT-200to400": 42.27,
						"DYJetsToLL_M-4to50_HT-400to600": 4.05,
						"DYJetsToLL_M-4to50_HT-600toInf": 1.216,
						"DYJetsToLL_M-50_HT-70to100": 140.0,
						"DYJetsToLL_M-50_HT-100to200": 139.2,
						"DYJetsToLL_M-50_HT-200to400": 38.4,
						"DYJetsToLL_M-50_HT-400to600": 5.174,
						"DYJetsToLL_M-50_HT-600to800": 1.258,
						"DYJetsToLL_M-50_HT-800to1200": 0.5598,
						"DYJetsToLL_M-50_HT-1200to2500": 0.1305,
						"DYJetsToLL_M-50_HT-2500toInf": 0.002997,
						
						#WJets
						"WJetsToLNu_HT-70To100":1283.0, "WJetsToLNu_HT-100To200" : 1244.0, "WJetsToLNu_HT-200To400": 337.8, "WJetsToLNu_HT-400To600": 44.93, "WJetsToLNu_HT-600To800": 11.19, "WJetsToLNu_HT-800To1200": 4.926, "WJetsToLNu_HT-1200To2500" : 1.152, "WJetsToLNu_HT-2500ToInf" : 0.02646, 
						#SM Higgs
						"ZH125": 0.7544*0.0621, "ggZHLL125":0.1223 * 0.062 * 3 * 0.033658, "ggZHNuNu125": 0.1223*0.062*0.2,"ggZHQQ125": 0.1223*0.062*0.6991, "toptopH125": 0.5033*0.062, #"ggH125": 48.30* 0.0621, "qqH125": 3.770 * 0.0621, "WPlusH125": 
						
						#QCD
						"QCD_HT50to100": 186100000.0, "QCD_HT100to200": 23630000.0, "QCD_HT200to300": 1554000.0, "QCD_HT300to500": 323800.0, "QCD_HT500to700": 30280.0, 
						"QCD_HT700to1000": 6392.0, "QCD_HT1000to1500": 1118.0, "QCD_HT1500to2000": 108.9, "QCD_HT2000toInf": 21.93,   
						}	
#Lumi_2018 = 59830

Lumi_Year_Dict = {"2018": 59830, "2017": 41500, "2016": 36670}

def weight_calc(sample,numEvents=1,lumi_val):
	if ("Signal" in sample):
		return lumi_val*xSection_Dictionary["Signal"]/numEvents
	else:
		return lumi_val*xSection_Dictionary[sample]/numEvents

#Era Enumeration
class RunEra_Enum(Enum):
	MC_2018=0
	UL_2018_A=1
	UL_2018_B=2
	UL_2018_C=3
	UL_2018_D=4

#Phi corrections
def PhiCorrections(x,y):
	if (x == 0 and y > 0):
		corrected_phi = np.pi
	elif (x == 0 and y < 0):
		corrected_phi = -np.pi
	elif (x > 0):
		corrected_phi = np.arctan(y/x)
	elif (x < 0 and y > 0):
		corrected_phi = np.arctan(y/x) + np.pi
	elif (x < 0 and y < 0):
		corrected_phi = np.arctan(y/x) + np.pi
	else:
		corrected_phi = 0

	return corrected_phi

#Vectorize the phi corrections
vec_PhiCorrections = np.vectorize(PhiCorrections)

#MET phi crrections
def METPhi_Corrections(uncorrMET_pt, uncorrMET_phi, run_num, isData, nPV, year="2018"):
	MET_Phi_Corr = {"MET_pt_corr": uncorrMET_pt, "MET_phi_corr": uncorrMET_phi}
	runera = -1

	#Correct nPV (if nPV >= 100 nPV = 100 done in array friendly manner)
	#nPV = np.floor((nPV % 100)/nPV)*nPV + np.floor(1/np.pow(2,np.floor(nPV % 100)/nPV))*100
	nPV = ak.where(nPV > 100, ak.ones_like(nPV)*100, nPV)

	#Set run era
	if (year == "2018"):
		if (not(isData)):
			runera = RunEra_Enum["MC_2018"]
		else:
			if (ak.all(run_num) >= 315252 and ak.all(run_num) <= 316995):
				runera = RunEra_Enum["UL_2018_A"]
			if (ak.all(run_num) >= 316998 and ak.all(run_num) <= 319312):
				runera = RunEra_Enum["UL_2018_B"]
			if (ak.all(run_num) >= 319313 and ak.all(run_num) <= 320393):
				runera = RunEra_Enum["UL_2018_C"]
			if (ak.all(run_num) >= 320394 and ak.all(run_num) <= 325273):
				runera = RunEra_Enum["UL_2018_D"]

	#METX and METY corrections
	METX_Corr = ak.zeros_like(MET_Phi_Corr["MET_pt_corr"])
	METY_Corr = ak.zeros_like(MET_Phi_Corr["MET_pt_corr"])
	if (runera == RunEra_Enum["UL_2018_A"]):
		METX_Corr = -(0.362865*nPV -1.94505)
		METY_Corr = -(0.0709085*nPV -0.307365)
	if (runera == RunEra_Enum["UL_2018_B"]):
		METX_Corr = -(0.492083*nPV -2.93552)
		METY_Corr = -(0.17874*nPV -0.786844)
	if (runera == RunEra_Enum["UL_2018_C"]):
		METX_Corr = -(0.521349*nPV -1.44544)
		METY_Corr = -(0.118956*nPV -1.96434)
	if (runera == RunEra_Enum["UL_2018_D"]):
		METX_Corr = -(0.531151*nPV -1.37568)
		METY_Corr = -(0.0884639*nPV -1.57089)
	if (runera == RunEra_Enum["MC_2018"]):
		METX_Corr = -(0.296713*nPV -0.141506)
		METY_Corr = -(0.115685*nPV +0.0128193)

	#Obtain corectected MET
	CorrectedMET_x = uncorrMET_pt*np.cos(uncorrMET_phi) + METX_Corr
	CorrectedMET_y = uncorrMET_pt*np.cos(uncorrMET_phi) + METX_Corr

	CorrectedMET = np.sqrt(CorrectedMET_x**2 + CorrectedMET_y**2)

	CorrectedPhi = vec_PhiCorrections(CorrectedMET_x,CorrectedMET_y)

	MET_Phi_Corr["MET_pt_corr"] = CorrectedMET
	MET_Phi_Corr["MET_phi_corr"] =	CorrectedPhi

	return MET_Phi_Corr

#Use numba to speed up the loop
@numba.njit
def find_Z_Candidates(event_leptons, builder):
	"""
	For a given collection of leptons (with at least 4 leptons) construct and count Z bosons
	"""
	for lepton in event_leptons:
		paired_set = {-1} #Set of already paired indicies
		ZMult = 0
		builder.begin_list()
		for i in range(len(lepton)): #Loop over all leptons
			if i in paired_set: #Avoid double pairings
				continue
			for j in range(i +1, len(lepton)):
				if j in paired_set: #Avoid double pairings
					continue
				if (lepton[i].charge + lepton[j].charge != 0): #Impose 0 eletric charge
					continue
				candidate_mass = np.sqrt((lepton[i].E + lepton[j].E)**2 - (lepton[i].Px + lepton[j].Px)**2 - (lepton[i].Py + lepton[j].Py)**2 - (lepton[i].Pz + lepton[j].Pz)**2)
				if (candidate_mass > 80 and candidate_mass < 100): #Valid Z Boson
					ZMult += 1
					paired_set.add(j) #Add current index to paired set
					break
		
		#Add Z_multiplicity for event to output
		builder.integer(ZMult)
		builder.end_list()
	return builder

def delta_phi(vec1,vec2):
	return (vec1.phi - vec2.phi + pi) % (2*pi) - pi	

def MET_delta_phi(part1,MET_obj):
	return (part1.phi - MET_obj.MET_Phi + pi) % (2*pi) - pi

def deltaR(part1, part2):
	return np.sqrt((part2.eta - part1.eta)**2 + (delta_phi(part1,part2))**2)

def single_mass(part1):
	return np.sqrt((part1.E)**2 - (part1.Px)**2 - (part1.Py)**2 - (part1.Pz)**2)

def four_mass(part_arr): #Four Particle mass assuming each event has 4 particles
	return np.sqrt((part_arr[0].E + part_arr[1].E + part_arr[2].E + part_arr[3].E)**2 - (part_arr[0].Px + part_arr[1].Px + part_arr[2].Px + part_arr[3].Px)**2 - 
		(part_arr[0].Py + part_arr[1].Py + part_arr[2].Py + part_arr[3].Py)**2 - 
		(part_arr[0].Pz + part_arr[1].Pz + part_arr[2].Pz + part_arr[3].Pz)**2)

class Analysis4TauProcessor(processor.ProcessorABC):
	def __init__(self, sumWEvents_Dict, use_DBT, parquet_loc = "", nBoostedTaus = 4, Trigger_Code = 3, Tau_WP = 0.90, year = "2018"): #Additional arguements can be added later
		#Initial variables
		self.isData = False #Default assumption is MC
		self.nBoostedTau_Selec = nBoostedTaus #Number of tau selections
		self.sumWEvents_Dict = sumWEvents_Dict
		self.year = year
		self.tauWP = Tau_WP
		self.useDBT = use_DBT
		self.parquet_loc = parquet_loc

		#Work out Triggering logic
		self.Mu_Trigger = False
		self.HT_Trigger = False
		self.ApplyTrigger = False
		if (np.bitwise_and(Trigger_Code,1) != 0):
			self.ApplyTrigger = True
			self.Mu_Trigger = True
		if (np.bitwise_and(Trigger_Code,2) != 0):
			self.ApplyTrigger = True
			self.HT_Trigger = True

		#Corrections
		self.lumi_mask = {
			"2018": LumiMask(jsonfile=GOLDEN_JSON[year].expanduser())
			"2016APV": LumiMask(jsonfile=GOLDEN_JSON[year].expanduser())
			"2016NonAPV": LumiMask(jsonfile=GOLDEN_JSON[year].expanduser())
		}

		self.MuonID = {
			"2018": Muon_ID(year),
		}
		
		self.MuonTrigger = {
			"2018": Muon_Trigger(year),
		}

	def process(self, events):
		try:
			vector.register_awkward()
			#Begin by checking if running on data or sample
			dataset = events.metadata['dataset']
			if ("Data_" in dataset): #Check to see if running on data
				print("Is Data")
				self.isData = True	
		
			#Objects for analysis
			event_level = ak.zip(
				{
					"METHTMHT_Trigger": events.HLT_PFHT500_PFMET100_PFMHT100_IDTight,
					"Mu_Trigger": events.HLT_Mu50,
					"MET_pt": events.MET_pt,
					"MET_Phi": events.MET_phi,
					"event_weight": ak.ones_like(events.MET_pt), #*0.9,
					"n_electrons": ak.zeros_like(events.MET_pt),
					"n_muons": ak.zeros_like(events.MET_pt),
					"n_tau_electrons": ak.zeros_like(events.MET_pt),
					"n_tau_muons": ak.zeros_like(events.MET_pt),
					"n_tau_hadronic": ak.zeros_like(events.MET_pt),
					"event_num": events.event,
					"run": events.run,
					"Lumi" : events.luminosityBlock,
					"PV_ndof": events.PV_ndof,
					"PV_z": events.PV_z,
					"PV_x": events.PV_x,
					"PV_y": events.PV_y,
					"Num_PV": events.PV_npvs,
					"nFatJet": events.nFatJet,
					"Flag_goodVertices": events.Flag_goodVertices,
					"Flag_globalSuperTightHalo2016Filter": events.Flag_globalSuperTightHalo2016Filter,
					"Flag_HBHENoiseFilter": events.Flag_HBHENoiseFilter,
					"Flag_HBHENoiseIsoFilter": events.Flag_HBHENoiseIsoFilter,
					"Flag_EcalDeadCellTriggerPrimitiveFilter": events.Flag_EcalDeadCellTriggerPrimitiveFilter,
					"Flag_BadPFMuonFilter": events.Flag_BadPFMuonFilter,
					"Flag_BadPFMuonDzFilter": events.Flag_BadPFMuonDzFilter,
					"Flag_hfNoisyHitsFilter": events.Flag_hfNoisyHitsFilter,
					"Flag_eeBadScFilter": events.Flag_eeBadScFilter,
					"Flag_ecalBadCalibFilter": events.Flag_ecalBadCalibFilter,
					#"genWeight": events.genWeight
				},
				with_name="EventArray",
				behavior=candidate.behavior,
			)
			boostedtau = ak.zip( 
				{
					"pt": events.boostedTau_pt,
					"Px": events.boostedTau_pt*np.cos(events.boostedTau_phi),
					"Py": events.boostedTau_pt*np.sin(events.boostedTau_phi),
					"Pz": (events.boostedTau_pt/np.sin(2*np.arctan(np.exp(-events.boostedTau_eta))))*np.cos(2*np.arctan(np.exp(-events.boostedTau_eta))),
					"E": np.sqrt((events.boostedTau_pt/np.sin(2*np.arctan(np.exp(-events.boostedTau_eta))))**2 + events.boostedTau_mass**2),
					"mass": events.boostedTau_mass,
					"eta": events.boostedTau_eta,
					"phi": events.boostedTau_phi,
					"nBoostedTau": events.nboostedTau,
					"charge": events.boostedTau_charge,
					#"iso": events.boostedTau_idDeepTau2018v2p7VSjet,
					"iso": events.boostedTau_idDeepTau2018v2p7VSjet,
					"MVA": events.boostedTau_rawMVAoldDM2017v2,
					"DBT": events.boostedTau_rawDeepTau2018v2p7VSjet,
                    "DBT_bit": events.boostedTau_idDeepTau2018v2p7VSjet,
                    "MVA_bit": events.boostedTau_idMVAoldDM2017v2,
					"decay": events.boostedTau_idDecayModeOldDMs,
				},
				with_name="BoostedTauArray",
				behavior=candidate.behavior,
			)
			electron = ak.zip(
				{
					"pt": events.Electron_pt,
					"eta": events.Electron_eta,
					"phi": events.Electron_phi,
					"charge": events.Electron_charge,
					"nElectron": events.nElectron,
					"Px": events.Electron_pt*np.cos(events.Electron_phi),
					"Py": events.Electron_pt*np.sin(events.Electron_phi),
					"Pz": events.Electron_pt*np.tan(2*np.arctan(np.exp(-events.Electron_eta)))**-1,
					"E": np.sqrt(events.Electron_pt**2 + (events.Electron_pt/np.tan(2*np.arctan(np.exp(-events.Electron_eta))))**2 + events.Electron_mass**2),
					"mass": events.Electron_mass, 
					"SCEta": events.Electron_deltaEtaSC,
					"IDMVANoIso": events.Electron_mvaNoIso,
					"RelIso": events.Electron_pfRelIso03_all,
						
				},
				with_name="ElectronArray",
				behavior=candidate.behavior,
				
			)
			muon = ak.zip(
				{
					"pt": events.Muon_pt,
					"eta": events.Muon_eta,
					"phi": events.Muon_phi,
					"charge": events.Muon_charge,
					"nMuon": events.nMuon,
					"Px": events.Muon_pt*np.cos(events.Muon_phi),
					"Py": events.Muon_pt*np.sin(events.Muon_phi),
					"Pz": events.Muon_pt*np.tan(2*np.arctan(np.exp(-events.Muon_eta)))**-1,
					"E": np.sqrt(events.Muon_pt**2 + (events.Muon_pt/np.tan(2*np.arctan(np.exp(-events.Muon_eta))))**2 + events.Muon_mass**2),
					"nMu": events.nMuon,
					"mass": events.Muon_mass, 
					"IDSelec": events.Muon_mediumId,
					#"IDSelec": events.Muon_tightId,
					"D0": events.Muon_dxy,
					"Dz": events.Muon_dz,
					"LooseId": events.Muon_looseId,
					"RelIso": events.Muon_pfRelIso04_all,
						
				},
				with_name="MuonArray",
				behavior=candidate.behavior,
				
			)

			AK8Jet = ak.zip(
				{
					"AK8JetDropMass": events.FatJet_msoftdrop,
					"pt": events.FatJet_pt,
					"eta": events.FatJet_eta,
					"phi": events.FatJet_phi,
					"nAK8Jet": events.nFatJet,
					"softDropM": events.FatJet_msoftdrop,
					"Id": events.FatJet_jetId,
					"mass": events.FatJet_mass, 
				},
				with_name="AK8JetArray",
				behavior=candidate.behavior,
			)
			
			Jet = ak.zip(
				{
					"pt": events.Jet_pt,
					"JetId": events.Jet_jetId, #Not sure that this is correct
					"eta": events.Jet_eta,
					"phi": events.Jet_phi,
					"mass": events.Jet_mass,
					"nJet": events.nJet,
					#"DeepCSVTags_b": events.Jet_btagCSVV2,
					"DeepCSVTags_b": events.Jet_btagDeepB,
				},
				with_name="PFJetArray",
				behavior=candidate.behavior,
			)

			#Gen level information
			if (not(self.isData)):
				GenPart = ak.zip(
						{
							"pt": events.GenPart_pt,
							"id": events.GenPart_pdgId,
							"status": events.GenPart_status,
							"mother_indx": events.GenPart_genPartIdxMother,
							"mass": events.GenPart_mass,
							"eta": events.GenPart_eta,
							"phi": events.GenPart_phi,
						},
						with_name="GenParticleArray",
						behavior=candidate.behavior, 
				)
			
			print("!!!=====Dataset=====!!!!")	
			print(type(dataset))
			print(dataset)

			if not(self.isData):
				#print("Is MC events are equal to gen weights")
				event_level["event_weight"] = events.genWeight #Set the event weight to the gen weight
				event_level["Pileup_nTrueInt"] = events.Pileup_nTrueInt
			

			#############
			#Set Up Histograms
			#############	

			#Control Regions Axis
			region_array = ["All","ZCR","TCR","FakeCR","Signal"]
			#region_array = ["All","TCR","NotTCR","ZCR","NotZCR"]
			#region_array = ["All","TightTCR","NotTCR","LooseTCR","ZCR","NotZCR"] #"NotZCR"]
			#region_array = ["All"] 
			category_axis = hist.axis.StrCategory(region_array, growth=False, name = "category")

			#Basic Kinematic histograms Boosted tau
			h_boostedtau_pT_Trigger = hist.Hist.new.Regular(20,0,600,label = r"Boosted $\tau$ $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Leadingboostedtau_pT_Trigger = hist.Hist.new.Regular(20,0,600,label = r"Boosted $\tau$ Leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Subleadingboostedtau_pT_Trigger = hist.Hist.new.Regular(20,0,600,label = r"Boosted $\tau$ Subleading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Thirdleadingboostedtau_pT_Trigger = hist.Hist.new.Regular(20,0,600,label = r"Boosted $\tau$ 3rd-leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Fourthleadingboostedtau_pT_Trigger = hist.Hist.new.Regular(20,0,600,label = r"Boosted $\tau$ 4th-leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_boostedtau_eta_Trigger = hist.Hist.new.Regular(20,-4,4,label = r"Boosted $\tau$ $\eta$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_boostedtau_phi_Trigger = hist.Hist.new.Regular(20,-pi,pi,label = r"Boosted$\tau$ $\phi$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_boostedtau_raw_iso_Trigger = hist.Hist.new.Regular(20,-1,1,label=r"Raw MVA Score",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_boostedtau_eta_PreSelections = hist.Hist.new.Regular(20,-4,4,label = r"Boosted $\tau$ $\eta$",overflow = True).Double()
			
			#Basic Kinematic histograms leptons (muons and electrons)
			h_electron_pT_Trigger = hist.Hist.new.Regular(15,0,300, label = r"e $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Leadingelectron_pT_Trigger = hist.Hist.new.Regular(15,0,300, label = r"e Leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_electron_eta_Trigger = hist.Hist.new.Regular(20,-4,4, label = r"e $\eta$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_electron_phi_Trigger = hist.Hist.new.Regular(20,-pi,pi, label = r"e Leading $\phi$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_muon_pT_Trigger = hist.Hist.new.Regular(15,0,600, label = r"$\mu$ $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Leadingmuon_pT_Trigger = hist.Hist.new.Regular(10,0,500, label = r"$\mu$ Leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_muon_eta_Trigger = hist.Hist.new.Regular(20,-4,4, label = r"$\mu$ $\eta$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Leadingmuon_eta_Trigger = hist.Hist.new.Regular(20,-4,4, label = r"$\mu$ $\eta$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_muon_phi_Trigger = hist.Hist.new.Regular(20,-pi,pi, label = r"$\mu$ $\phi$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			
			#Basic Kinematic histograms Jets (check which Jets most useful based on 
			h_Jet_pT_Trigger = hist.Hist.new.Regular(50,0,700, label = r"Jet $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_LeadingJet_pT_Trigger = hist.Hist.new.Regular(50,0,700, label = r"Jet Leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Jet_eta_Trigger = hist.Hist.new.Regular(20,-4,4, label = r"Jet $\eta$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Jet_phi_Trigger = hist.Hist.new.Regular(20,-pi,pi, label = r"Jet $\phi$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_AK8Jet_pT_Trigger = hist.Hist.new.Regular(50,0,700, label = r"AK8Jet $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_LeadingAK8Jet_pT_Trigger = hist.Hist.new.Regular(50,0,700, label = r"AK8Jet Leading $p_T$ [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_AK8Jet_eta_Trigger = hist.Hist.new.Regular(20,-4,4, label = r"AK8Jet $\eta$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_AK8Jet_phi_Trigger = hist.Hist.new.Regular(20,-pi,pi, label = r"AK8Jet $\phi$",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_nAK8Jet_Trigger = hist.Hist.new.Regular(10,0,10, label=r"Number of AK8Jets",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			
			#Add MET, HT and MHT histogram
			h_MET_Trigger = hist.Hist.new.Regular(20,0,500, label=r"MET [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_HT_Trigger = hist.Hist.new.Regular(40,0,1200, label=r"HT [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_MHT_Trigger = hist.Hist.new.Regular(20,0,500, label=r"MHT [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()

			#Add Z Multiplicity and BJet multiplicity
			h_ZMult = hist.Hist.new.Regular(6,0,6, label=r"Z Boson Multiplicity",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_bJetMult = hist.Hist.new.Regular(6,0,6, label = r"b-Jet Multiplicity",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_ZMultElec = hist.Hist.new.Regular(6,0,6, label=r"Z Boson Multiplicity (from electrons)",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_ZMultMuon = hist.Hist.new.Regular(6,0,6, label=r"Z Boson Multiplicity (from muons)",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()

			#Add MVA and DBT histograms
			h_DBTVar = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_MVAVar = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).Double()

			#Add di-Tau Invariant masses before selection
			h_leadDiTauMass = hist.Hist.new.Regular(100,0,250, label=r"Leading di-$\tau$ Mass", overflow = True).Double()
			h_subLeadDiTauMass = hist.Hist.new.Regular(100,0,250, label=r"Subleading di-$\tau$ Mass", overflow = True).Double()

			#Add MVA and DBT Histgorams produced at each tau cut
			h_DBTVar_PreTrigger = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_DBTVar_Trigger = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_MVAVar_Trigger = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).Double()
			#h_DBTVar_LeadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_MVAVar_LeadTau = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).Double()
			#h_DBTVar_SubleadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_MVAVar_SubleadTau = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).Double()
			#h_DBTVar_ThirdleadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_MVAVar_ThirdleadTau = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).Double()
			#h_DBTVar_FourthleadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).Double()
			h_MVAVar_FourthleadTau = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).Double()

			h_DBTVar_FinalSelec_Full = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_MVAVar_FinalSelec_Full = hist.Hist.new.Regular(100,-1,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_FinalSelec = hist.Hist.new.Regular(100,self.tauWP,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_MVAVar_FinalSelec = hist.Hist.new.Regular(100,self.tauWP,1, label=r"boostedTau_rawMVAoldDM2017v2", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			
			h_DBTVar_LeadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_SubleadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_ThirdleadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_FourthleadTau = hist.Hist.new.Regular(100,0,1, label=r"boostedTau_rawDeepTau2018v2p7VSjet", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
		
			#Plot DBT distributions by isolation value as determined by the DBT raw score 
			h_DBTVar_LeadIsoTau = hist.Hist.new.Regular(100,0,1, label=r"DBT raw score of most isolated tau", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_SubleadIsoTau = hist.Hist.new.Regular(100,0,1, label=r"DBT raw score of second most isolated tau", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_ThirdleadIsoTau = hist.Hist.new.Regular(100,0,1, label=r"DBT raw score of third most isolated tau", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_DBTVar_FourthleadIsoTau = hist.Hist.new.Regular(100,0,1, label=r"DBT raw score of fourth most isolated tau", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()

			#Gen Materials
			h_Gen_X_Mass = hist.Hist.new.Regular(100,0,4000, label = r"Gen X Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_Gen_DiHiggs_Mass = hist.Hist.new.Regular(100,0,4000, label = r"Gen Di-Higgs Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_Gen_FourTau_Mass = hist.Hist.new.Regular(100,0,4000, label = r"Gen 4$\tau$ Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()


			#di-boosted tau delta Rs
			h_leading_boostedtau_deltaR = hist.Hist.new.Regular(10,0,5, label = r"Leading boosted $\tau$ pair $\Delta$R",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_nextleading_boostedtau_deltaR = hist.Hist.new.Regular(10,0,5, label = r"Next leading boosted $\tau$ pair $\Delta$R",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()

			#Di-tau charge
			h_leading_Charge = hist.Hist.new.Regular(11,-5,5, label = r"Leading boosted $\tau$ pair charge", overflow = False).StrCat(region_array, growth = False, name = "region").Weight()
			h_nextleading_Charge = hist.Hist.new.Regular(11,-5,5, label = r"Next leading boosted $\tau$ pair charge", overflow = False).StrCat(region_array, growth = False, name = "region").Weight()

			#Reconstructed Mass
			h_FourTau_Mass = hist.Hist.new.Regular(15,0,3000,label=r"Reconstructed Radion Mass [GeV]",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()

			#Lepton count histograms
			h_Electron_Count = hist.Hist.new.Regular(10,0,10,label=r"Number of Electrons per Event",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()
			h_Muon_Count = hist.Hist.new.Regular(10,0,10,label=r"Number of Muons per Event",overflow = True).StrCat(region_array, growth=False, name = "region").Weight()

			#Add cutflow and N-1 tables
			if (self.ApplyTrigger):
				h_CutFlow = hist.Hist.new.StrCategory(["SkimOnly","Trigger""LeadingBoostedTau","SubleadingBoostedTau","3rdLeadingBoostedTau","4thLeadingBoostedTau","VisMassSelec","Higgs_dR"]).Double()
			else:
				h_CutFlow = hist.Hist.new.StrCategory(["SkimOnly","LeadingBoostedTau","SubleadingBoostedTau","3rdLeadingBoostedTau","4thLeadingBoostedTau","VisMassSelec","Higgs_dR"]).Double()
			
			#Obtain the cross section lumi scale factor	
			if (self.isData):
				CrossSec_Weight = 1 
		#	elif "Signal" in dataset:
		#		CrossSec_Weight = weight_calc(dataset,self.sumWEvents_Dict[dataset])
			else:
				print("==============================CrossSecStuff=================================")
				print("Current Data set: %s"%dataset)
				print(self.sumWEvents_Dict[dataset])
				CrossSec_Weight = weight_calc(dataset,self.sumWEvents_Dict[dataset],Lumi_Year_Dict[year])
				print("==============================EndCrossSecStuff=================================")

			#Obtain MHT
			Jet_MHT = Jet[Jet.pt > 30]
			Jet_MHT = Jet_MHT[np.abs(Jet_MHT.eta) < 5]
			Jet_MHT = Jet_MHT[Jet_MHT.JetId > 0.5]
			event_level["MHT_x"] = ak.sum(Jet_MHT.pt*np.cos(Jet_MHT.phi),axis=1,keepdims=False) 
			event_level["MHT_y"] = ak.sum(Jet_MHT.pt*np.sin(Jet_MHT.phi),axis=1,keepdims=False)
			event_level["MHT"] = np.sqrt(event_level.MHT_x**2 + event_level.MHT_y**2)
			del Jet_MHT
			
			#Obtain HT
			Jet_HT = Jet[Jet.pt > 30]
			Jet_HT = Jet_HT[np.abs(Jet_HT.eta) < 3]
			Jet_HT = Jet_HT[Jet_HT.JetId > 0.5]
			event_level["HT"] = ak.sum(Jet_HT.pt, axis=1, keepdims=False) 
			del Jet_HT
			
			#############
			#Corrections
			#############
			if (ak.num(event_level.run,axis=0) > 0):
				METPhiCorrections = METPhi_Corrections(uncorrMET_pt = event_level.MET_pt,uncorrMET_phi = event_level.MET_Phi, run_num = event_level.run, isData = self.isData, nPV = event_level.Num_PV, year=year)
				event_level["MET_pt"]= METPhiCorrections["MET_pt_corr"]
				event_level["MET_Phi"]= METPhiCorrections["MET_phi_corr"]

			#Corrections to be applied to inidiviual backgrounds
			if (not(self.isData)): 
				#Top pT reweighting
				if ("TTTo" in dataset): # or "ST_" in dataset):
					gen_top = GenPart[(GenPart.id == 6) & (GenPart.status == 22)] 
					gen_antitop = GenPart[(GenPart.id == -6) & (GenPart.status == 22)]
					SF_top = 0.103*np.exp(-0.0118*gen_top.pt) - 1.34e-4*gen_top.pt + 0.973
					SF_antitop = 0.103*np.exp(-0.0118*gen_antitop.pt) - 1.34e-4*gen_antitop.pt + 0.973
					topPtWeight = ak.firsts(np.sqrt(SF_top*SF_antitop))
				elif ("ST_" in dataset):
					gen_top = GenPart[(abs(GenPart.id) == 6) & (GenPart.status == 22)]
					SF_top = 0.103*np.exp(-0.0118*gen_top.pt) - 1.34e-4*gen_top.pt + 0.973
					topPtWeight = ak.firsts(SF_top)
				else:
					topPtWeight = ak.ones_like(event_level.run)

				event_level["event_weight"] = event_level.event_weight*topPtWeight #Update event_weight
			
				#QCD EWK Corrections 
				if (("DYJetsToLL_M-50" in dataset or "DYJetstoLL_M-4To50" in dataset) and ak.num(event_level.run,axis=0) > 0):
				#if ("DYJetsToLL_M-50" in dataset or "DYJetstoLL_M-4To50" in dataset):
					gen_Z = GenPart[(GenPart.id == 23) & (GenPart.status == 22)]	
					qcdZWeight = kFactor.getQCDZ(ak.firsts(gen_Z.pt))	 
					genZ_pt_NoneHandling = ak.fill_none(ak.firsts(gen_Z.pt),-999)
					ewkZWeight = kFactor.getEWKZ(genZ_pt_NoneHandling)
					combinedWZgenpTWeight = ewkZWeight*qcdZWeight*0.934
				elif ("WJets" in dataset and ak.num(event_level.run,axis=0) > 0):
					gen_W = GenPart[(abs(GenPart.id) == 24) & (GenPart.status == 22)]	
					qcdWWeight = kFactor.getQCDW(ak.firsts(gen_W.pt))	 
					genW_pt_NoneHandling = ak.fill_none(ak.firsts(gen_W.pt),-999)
					ewkWWeight = kFactor.getEWKW(genW_pt_NoneHandling)	 
					combinedWZgenpTWeight = ewkWWeight*qcdWWeight*0.9135
				else:
					if (ak.num(event_level.run,axis=0) > 0):
						combinedWZgenpTWeight = ak.ones_like(event_level.run)
			  
				if (ak.num(event_level.run,axis=0) > 0):
					event_level["event_weight"] = event_level.event_weight*combinedWZgenpTWeight #Update event_weight
					event_level["event_weight"] = ak.fill_none(event_level.event_weight,1) #Edge cases
				#Pile Up Reweighting
				#PU_reweight = PU_Reweight.getPUSF(event_level.Pileup_nTrueInt, era = str(2018), var = 'nominal')
				PU_reweight = getPUSF(event_level.Pileup_nTrueInt, era = str(2018), var = 'nominal')
				event_level["event_weight"] = event_level.event_weight*PU_reweight

				#Muon SFs
				#Muon ID Set
				muon_SF_Map = (muon.pt > 50) & (abs(muon.eta) < 2.4)
				n_Muon = ak.num(muon[muon_SF_Map])
				MuonID_SF = self.MuonID["2018"]["NUM_probe_TightRelTkIso_DEN_MediumIDProbes"].evaluate(abs(ak.to_numpy(ak.flatten(muon[muon_SF_Map].eta))),ak.to_numpy(ak.flatten(muon[muon_SF_Map].pt)),"nominal")	

				#Muon Trigger SF
				MuonTrigger_SF = self.MuonTrigger["2018"]["NUM_HLT_DEN_MediumIDTightRelIsoProbes"].evaluate(abs(ak.to_numpy(ak.flatten(muon[muon_SF_Map].eta))),ak.to_numpy(ak.flatten(muon[muon_SF_Map].pt)),"nominal")

				#Combine Muon and Trigger scale factors
				MuonSF = MuonID_SF*MuonTrigger_SF
				MuonSF = ak.unflatten(MuonSF,n_Muon)
				Muon_Weight = ak.prod(MuonSF,axis=-1)
				event_level["event_weight"] = event_level.event_weight*Muon_Weight
			
			#Data Corrections (may need to move around and futz with where this is)
			if (self.isData):
				#GOLDENJSON selection
				lumi_mask_arr = self.lumi_mask[year](events.run, events.luminosityBlock)
				
				#Apply lumi mask selection to objects
				boostedtau = boostedtau[lumi_mask_arr]
				AK8Jet = AK8Jet[lumi_mask_arr]
				Jet = Jet[lumi_mask_arr]
				electron = electron[lumi_mask_arr]
				muon = muon[lumi_mask_arr]
				event_level = event_level[lumi_mask_arr]
			
			#Fill initial entries in skim and N-1 histograms (Old version raw counts not good for evaulatuing MC)
			n_Skim = np.size(event_level.nFatJet)
			#Count Gen leptons (set to nonsence number so if you see this output than you know something went wrong)
			n_tau_Skim = -999 
			n_electron_Skim = -999
			n_muon_Skim = -999 
			if (self.isData):
				w_Skim = n_Skim
			else:
				if ("Signal" in dataset):
					w_Skim = n_Skim
				else:
					w_Skim = ak.sum(event_level.event_weight*CrossSec_Weight)
				#Count Gen leptons
				n_tau_Skim = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
				n_electron_Skim = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
				n_muon_Skim = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
			h_CutFlow.fill("SkimOnly",weight=n_Skim)


			#Fill the MVA and the DBT histograms
			h_DBTVar.fill(ak.ravel(boostedtau.DBT))
			h_MVAVar.fill(ak.ravel(boostedtau.MVA))

			#h_NMinus1.fill("SkimOnly",weight=0)
			
			#############
			#Trigger and Offline Cuts
			#############
			n_Trigger = 0
			if (self.ApplyTrigger):
				if (self.isData): #Data Trigger Logic
					#Muon Data
					if ("Data_Mu" == dataset and self.Mu_Trigger):
						#HLT Trigger(s)
						mu_trigger_cond = event_level.Mu_Trigger
			
						boostedtau = boostedtau[mu_trigger_cond]
						AK8Jet = AK8Jet[mu_trigger_cond]
						Jet = Jet[mu_trigger_cond]
						electron = electron[mu_trigger_cond]
						muon = muon[mu_trigger_cond]
						event_level = event_level[mu_trigger_cond]

						#Muon Trigger offline selection
						nMuon_Cond = ak.any(muon.nMu > 0, axis = 1) 
						boostedtau = boostedtau[nMuon_Cond]
						AK8Jet = AK8Jet[nMuon_Cond]
						Jet = Jet[nMuon_Cond]
						electron = electron[nMuon_Cond]
						muon = muon[nMuon_Cond]
						event_level = event_level[nMuon_Cond]				

						#Combined pT eta and ID selection
						mu_selec_Mask = (
								(muon.pt > 52) &
								(abs(muon.eta) < 2.4) &
								(muon.IDSelec) 
						)
						mu_selec_cond = ak.any(mu_selec_Mask,axis=1)
						
						boostedtau = boostedtau[mu_selec_cond]
						AK8Jet = AK8Jet[mu_selec_cond]
						Jet = Jet[mu_selec_cond]
						electron = electron[mu_selec_cond]
						muon = muon[mu_selec_cond]
						event_level = event_level[mu_selec_cond]	

					#JetHT Data
					if ("Data_HT" == dataset and self.HT_Trigger):
					#	print("Applying JetHT Trigger (Data JetHT)")
					#	print("Event Count before Trigger+Selections: %d"%ak.num(event_level.HT,axis=0))
						#HLT Trigger(s)
						trigger_cond_METHTMHT = event_level.METHTMHT_Trigger
						boostedtau = boostedtau[trigger_cond_METHTMHT]
						AK8Jet = AK8Jet[trigger_cond_METHTMHT]
						Jet = Jet[trigger_cond_METHTMHT]
						electron = electron[trigger_cond_METHTMHT]
						muon = muon[trigger_cond_METHTMHT]
						event_level = event_level[trigger_cond_METHTMHT]

						#Offline Cuts
						HT_Cond = event_level.HT > 550
						MET_Cond = event_level.MET_pt > 110
						MHT_Cond = event_level.MHT > 110
						HTMETMHT_Selec = HT_Cond & MET_Cond & MHT_Cond
					
						boostedtau = boostedtau[HTMETMHT_Selec]
						AK8Jet = AK8Jet[HTMETMHT_Selec]
						Jet = Jet[HTMETMHT_Selec]
						electron = electron[HTMETMHT_Selec]
						muon = muon[HTMETMHT_Selec]
						event_level = event_level[HTMETMHT_Selec]
				
				else: #Triger MC logic
					#HLT Trigger(s)
					print("About to Apply both sets of triggers to MC")
					print("Event Count before Trigger+Selections: %d"%ak.num(event_level.HT,axis=0))
					init_event_count = ak.num(event_level.HT,axis=0) #Store initial number of events
					HT_trigger_event_count = 0
					mu_trigger_event_count = 0

					trigger_cond_mu = event_level.Mu_Trigger
			
					if (self.Mu_Trigger):
						boostedtau_mu =  boostedtau[trigger_cond_mu]
						AK8Jet_mu =  AK8Jet[trigger_cond_mu]
						Jet_mu =  Jet[trigger_cond_mu]
						electron_mu =  electron[trigger_cond_mu]
						muon_mu =  muon[trigger_cond_mu]
						GenPart_mu = GenPart[trigger_cond_mu]
						event_level_mu =  event_level[trigger_cond_mu]

						#Muon Trigger offline selection
						nMuon_Cond = ak.any(muon_mu.nMu > 0, axis = 1) 
						boostedtau_mu = boostedtau_mu[nMuon_Cond]
						AK8Jet_mu = AK8Jet_mu[nMuon_Cond]
						Jet_mu = Jet_mu[nMuon_Cond]
						electron_mu = electron_mu[nMuon_Cond]
						muon_mu = muon_mu[nMuon_Cond]
						GenPart_mu = GenPart_mu[nMuon_Cond]
						event_level_mu = event_level_mu[nMuon_Cond]				
							
						#Combined pT eta and ID selection
						mu_selec_Mask = (
								(muon_mu.pt > 52) &
								(abs(muon_mu.eta) < 2.4) &
								(muon_mu.IDSelec)
							)
						mu_selec_cond = ak.any(mu_selec_Mask,axis=1)
						
						boostedtau_mu = boostedtau_mu[mu_selec_cond]
						AK8Jet_mu = AK8Jet_mu[mu_selec_cond]
						Jet_mu = Jet_mu[mu_selec_cond]
						electron_mu = electron_mu[mu_selec_cond]
						muon_mu = muon_mu[mu_selec_cond]
						event_level_mu = event_level_mu[mu_selec_cond]	
						GenPart_mu = GenPart_mu[mu_selec_cond]
						
						#print("Single Muon Trigger and Selections Applied To MC %s"%dataset)
						#print("Event Count after Trigger+Selections: %d"%ak.num(event_level_mu.HT,axis=0))
						mu_trigger_event_count = ak.num(event_level_mu.HT,axis=0)

					#Fail Single Muon trigger and pass Jet HT Trigger
					if (self.Mu_Trigger):
						HT_TriggerCond = np.bitwise_not(event_level.Mu_Trigger) & (event_level.METHTMHT_Trigger)
					else:
						HT_TriggerCond = event_level.METHTMHT_Trigger

					if (self.HT_Trigger):
						boostedtau_HT = boostedtau[HT_TriggerCond]
						AK8Jet_HT = AK8Jet[HT_TriggerCond]
						Jet_HT = Jet[HT_TriggerCond]
						electron_HT = electron[HT_TriggerCond]
						muon_HT = muon[HT_TriggerCond]
						GenPart_HT = GenPart[HT_TriggerCond]
						event_level_HT = event_level[HT_TriggerCond]
						
						#Offline Cuts
						HTMETMHT_Selec = ((event_level_HT.HT > 550) &
											   (event_level_HT.MET_pt > 110) &
											   (event_level_HT.MHT > 110)
											)
						boostedtau_HT = boostedtau_HT[HTMETMHT_Selec]
						AK8Jet_HT = AK8Jet_HT[HTMETMHT_Selec]
						Jet_HT = Jet_HT[HTMETMHT_Selec]
						electron_HT = electron_HT[HTMETMHT_Selec]
						muon_HT = muon_HT[HTMETMHT_Selec]
						GenPart_HT = GenPart_HT[HTMETMHT_Selec]
						event_level_HT = event_level_HT[HTMETMHT_Selec]
					
						HT_trigger_event_count = ak.num(event_level_HT.HT,axis=0)

					#Recombine and Memory management
					if (self.Mu_Trigger and self.HT_Trigger):
						boostedtau = ak.concatenate((boostedtau_mu,boostedtau_HT))
						AK8Jet = ak.concatenate((AK8Jet_mu,AK8Jet_HT))
						Jet = ak.concatenate((Jet_mu,Jet_HT))
						electron = ak.concatenate((electron_mu,electron_HT))
						muon = ak.concatenate((muon_mu,muon_HT))
						GenPart = ak.concatenate((GenPart_mu, GenPart_HT))
						event_level = ak.concatenate((event_level_mu,event_level_HT))
						
						#Memory Management
						del boostedtau_mu, boostedtau_HT
						del AK8Jet_mu, AK8Jet_HT
						del Jet_mu, Jet_HT
						del electron_mu, electron_HT
						del muon_mu, muon_HT
						del GenPart_mu, GenPart_HT
						del event_level_mu, event_level_HT
					
					if (self.Mu_Trigger and not(self.HT_Trigger)):
						boostedtau = boostedtau_mu
						AK8Jet = AK8Jet_mu
						Jet = Jet_mu
						electron = electron_mu
						muon = muon_mu
						GenPart = GenPart_mu
						event_level = event_level_mu
						
						#Memory Management
						del boostedtau_mu
						del AK8Jet_mu
						del Jet_mu
						del electron_mu
						del muon_mu
						del GenPart_mu
						del event_level_mu
					
					if (not(self.Mu_Trigger) and self.HT_Trigger):
						boostedtau = boostedtau_HT
						AK8Jet = AK8Jet_HT
						Jet = Jet_HT
						electron = electron_HT
						muon = muon_HT
						GenPart = GenPart_HT
						event_level = event_level_HT
						
						#Memory Management
						del boostedtau_HT
						del AK8Jet_HT
						del Jet_HT
						del electron_HT
						del muon_HT
						del GenPart_HT
						del event_level_HT
					
				#	print("JetHT Trigger and Selections Applied To MC %s"%dataset)
				#	print("Event Count after Trigger+Selections: %d"%ak.num(event_level_HT.HT,axis=0))


					#Verify event counts make sense
					if (init_event_count < HT_trigger_event_count + mu_trigger_event_count):
						print("Counts don't make sense, have more events prior to trigger than after trigger")
						print("Count before trigger: %d"%init_event_count)
						print("Single Muon Selection count: %d"%mu_trigger_event_count)
						print("Jet HT selection count: %d"%HT_trigger_event_count)



				#Fill post trigger entries in skim and N-1 histograms
				n_Trigger = np.size(event_level.nFatJet)
				#Count Gen leptons (set to nonsence number so if you see this output than you know something went wrong)
				n_tau_Trigger = -999 
				n_electron_Trigger = -999
				n_muon_Trigger = -999 
				if (self.isData):
					w_Trigger = n_Trigger
				else:
					if ("Signal" in dataset):
						w_Trigger = n_Trigger
					else:
						w_Trigger = ak.sum(event_level.event_weight*CrossSec_Weight)
					#Count Gen leptons
					n_tau_Trigger = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
					n_electron_Trigger = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
					n_muon_Trigger = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
				h_CutFlow.fill("Trigger",weight=n_Trigger)
			
				h_DBTVar_Trigger.fill(ak.ravel(boostedtau.DBT))
				h_MVAVar_Trigger.fill(ak.ravel(boostedtau.MVA))

			#Force muon selection to check if that is the cause of the imbalance
			if (not(self.ApplyTrigger)):
				print("!!No Trigger + Selections!!")
				print("Forcing Muon selections on all objects")
				Muon_Events = ak.num(muon.pt,axis=1) > 0
				boostedtau = boostedtau[Muon_Events]
				AK8Jet = AK8Jet[Muon_Events]
				Jet = Jet[Muon_Events]
				electron = electron[Muon_Events]
				muon = muon[Muon_Events]
				event_level = event_level[Muon_Events]
			
				
			#############
			#Cut Selections
			#############
			#Noise Filters 
			Flag_Array = ["Flag_goodVertices", "Flag_globalSuperTightHalo2016Filter", "Flag_HBHENoiseFilter", "Flag_HBHENoiseIsoFilter", "Flag_EcalDeadCellTriggerPrimitiveFilter", "Flag_BadPFMuonFilter", "Flag_BadPFMuonDzFilter", "Flag_hfNoisyHitsFilter", "Flag_eeBadScFilter", "Flag_ecalBadCalibFilter"]
			flag_cond = event_level[Flag_Array[0]] #Initialize the condition as the first flag since logical and it with itself will act like an identiy operator
			
			for flag in Flag_Array:
				flag_cond = flag_cond & event_level[flag]
			
			boostedtau = boostedtau[flag_cond]
			AK8Jet = AK8Jet[flag_cond]
			Jet = Jet[flag_cond]
			electron = electron[flag_cond]
			muon = muon[flag_cond]
			event_level = event_level[flag_cond]	
			if (not(self.isData)):
				GenPart = GenPart[flag_cond]	

			#PV selections
			ndof_cond = event_level.PV_ndof > 4
			PVz_cond = np.abs(event_level.PV_z) < 24
			PVr_cond = np.sqrt(event_level.PV_x**2 + event_level.PV_y**2) < 2
			PV_Cond = ndof_cond & PVz_cond & PVr_cond
			
			boostedtau = boostedtau[PV_Cond]
			AK8Jet = AK8Jet[PV_Cond]
			Jet = Jet[PV_Cond]
			electron = electron[PV_Cond]
			muon = muon[PV_Cond]
			event_level = event_level[PV_Cond]	
			if (not(self.isData)):
				GenPart = GenPart[PV_Cond]

			n_PreTrigger = n_Skim #Set number of events left before trigger seleciton to PV selection	
			
			#Temp values of the Tau selections
			n_LeadBoostedTau = -1
			n_SubLeadBoostedTau = -1
			n_3rdLeadBoostedTau = -1
			n_4thLeadBoostedTau = -1

			h_boostedtau_eta_PreSelections.fill(ak.ravel(boostedtau.eta),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level.event_weight*CrossSec_Weight),ak.ones_like(boostedtau.eta))[0]))
				
			#Boosted tau selections
			if (self.nBoostedTau_Selec > 0):
				#Impose selections boosted taus
				pT_Cond = boostedtau.pt > 30
				eta_Cond = np.abs(boostedtau.eta) < 2.3
				decayMode_Cond = boostedtau.decay >= 0.5
				DBT_Iso_Cond = boostedtau.DBT >= self.tauWP #Using Raw Score
				MVA_Iso_Cond = boostedtau.MVA >= self.tauWP #Using Raw Score
				
				if (self.useDBT):
					boostedtau_selec_cond = pT_Cond & eta_Cond & decayMode_Cond & DBT_Iso_Cond
				else:
					boostedtau_selec_cond = pT_Cond & eta_Cond & decayMode_Cond & MVA_Iso_Cond
				
				boostedtau = boostedtau[boostedtau_selec_cond] #Apply selections to all individual taus
				#boostedtau_with_pt = boostedtau[boostedtau.pt > 30]
				#boostedtau_with_DBT = boostedtau[boostedtau.DBT >= 0.9]
			
				#Require events have at least 1 boosted tau
				#lead_boostedtau_cond = ak.num(boostedtau_with_pt,axis=1) >= 1
				#lead_boostedtau_cond = ak.num(boostedtau_with_DBT,axis=1) >= 1
				lead_boostedtau_cond = ak.num(boostedtau,axis=1) >= 1
					
				boostedtau = boostedtau[lead_boostedtau_cond]
				AK8Jet = AK8Jet[lead_boostedtau_cond]
				Jet = Jet[lead_boostedtau_cond]
				electron = electron[lead_boostedtau_cond]
				muon = muon[lead_boostedtau_cond]
				event_level = event_level[lead_boostedtau_cond]
				if (not(self.isData)):
					GenPart = GenPart[lead_boostedtau_cond]

				#Fill post leading tau selection entries in skim and N-1 histograms
				n_LeadBoostedTau = np.size(event_level.nFatJet)
				#Count Gen leptons (set to nonsence number so if you see this output than you know something went wrong)
				n_tau_LeadBoostedTau = -999 
				n_electron_LeadBoostedTau = -999
				n_muon_LeadBoostedTau = -999 
				if (self.isData):
					w_LeadBoostedTau = n_LeadBoostedTau 
				else:
					if ("Signal" in dataset):
						w_LeadBoostedTau = n_LeadBoostedTau
					else:
						w_LeadBoostedTau = ak.sum(event_level.event_weight*CrossSec_Weight)
					#Count Gen leptons
					n_tau_LeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
					n_electron_LeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
					n_muon_LeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
				h_CutFlow.fill("LeadingBoostedTau",weight=n_LeadBoostedTau)
				
				
				#Impose selections on Subleading boosted tau
				if (self.nBoostedTau_Selec > 1):
					#Require events have at least 2 boosted tau
					#boostedtau_with_pt = boostedtau[boostedtau.pt > 30]
					#boostedtau_with_DBT = boostedtau[boostedtau.DBT >= 0.9]
					#sublead_boostedtau_cond = ak.num(boostedtau_with_pt,axis=1) >= 2
					#sublead_boostedtau_cond = ak.num(boostedtau_with_DBT,axis=1) >= 2
					sublead_boostedtau_cond = ak.num(boostedtau,axis=1) >= 2
						
					boostedtau = boostedtau[sublead_boostedtau_cond]
					AK8Jet = AK8Jet[sublead_boostedtau_cond]
					Jet = Jet[sublead_boostedtau_cond]
					electron = electron[sublead_boostedtau_cond]
					muon = muon[sublead_boostedtau_cond]
					event_level = event_level[sublead_boostedtau_cond]
					if (not(self.isData)):
						GenPart = GenPart[sublead_boostedtau_cond]

					#Fill post subl-leading tau selection entries in skim and N-1 histograms
					n_SubLeadBoostedTau = np.size(event_level.nFatJet)
					#Count Gen leptons (set to nonsence number so if you see this output than you know something went wrong)
					n_tau_SubLeadBoostedTau = -999 
					n_electron_SubLeadBoostedTau = -999
					n_muon_SubLeadBoostedTau = -999 
					if (self.isData):
						w_SubLeadBoostedTau = n_SubLeadBoostedTau 
					else:
						if ("Signal" in dataset):
							w_SubLeadBoostedTau = n_SubLeadBoostedTau
						else:
							w_SubLeadBoostedTau = ak.sum(event_level.event_weight*CrossSec_Weight)
						#Count Gen leptons
						n_tau_SubLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
						n_electron_SubLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
						n_muon_SubLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
					h_CutFlow.fill("SubleadingBoostedTau",weight=n_SubLeadBoostedTau)
				
				#Impose selections on third-leading boosted tau
				if (self.nBoostedTau_Selec > 2):
					#Require events have at least 2 boosted tau
					#boostedtau_with_DBT = boostedtau[boostedtau.DBT >= 0.85]
					#thirdlead_boostedtau_cond = ak.num(boostedtau_with_DBT,axis=1) >= 3
					thirdlead_boostedtau_cond = ak.num(boostedtau,axis=1) >= 3
						
					boostedtau = boostedtau[thirdlead_boostedtau_cond]
					AK8Jet = AK8Jet[thirdlead_boostedtau_cond]
					Jet = Jet[thirdlead_boostedtau_cond]
					electron = electron[thirdlead_boostedtau_cond]
					muon = muon[thirdlead_boostedtau_cond]
					event_level = event_level[thirdlead_boostedtau_cond]
					if (not(self.isData)):
						GenPart = GenPart[thirdlead_boostedtau_cond]

					#Fill post 3rd leading tau selection entries in skim and N-1 histograms
					n_3rdLeadBoostedTau = np.size(event_level.nFatJet)
					#Count Gen leptons (set to nonsence number so if you see this output than you know something went wrong)
					n_tau_3rdLeadBoostedTau = -999 
					n_electron_3rdLeadBoostedTau = -999
					n_muon_3rdLeadBoostedTau = -999 
					if (self.isData):
						w_3rdLeadBoostedTau = n_3rdLeadBoostedTau 
					else:
						if ("Signal" in dataset):
							w_3rdLeadBoostedTau = n_3rdLeadBoostedTau
						else:
							w_3rdLeadBoostedTau = ak.sum(event_level.event_weight*CrossSec_Weight)
						#Count Gen leptons
						n_tau_3rdLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
						n_electron_3rdLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
						n_muon_3rdLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
					h_CutFlow.fill("3rdLeadingBoostedTau",weight=n_3rdLeadBoostedTau)
				
				#Impose selections on fourth-leading boosted tau
				if (self.nBoostedTau_Selec > 3):
					#Require events have at least 2 boosted tau
					#boostedtau_with_DBT = boostedtau[boostedtau.DBT >= 0.85]
					#fourthlead_boostedtau_cond = ak.num(boostedtau_with_DBT,axis=1) >= 4
					fourthlead_boostedtau_cond = ak.num(boostedtau,axis=1) >= 4
						
					boostedtau = boostedtau[fourthlead_boostedtau_cond]
					AK8Jet = AK8Jet[fourthlead_boostedtau_cond]
					Jet = Jet[fourthlead_boostedtau_cond]
					electron = electron[fourthlead_boostedtau_cond]
					muon = muon[fourthlead_boostedtau_cond]
					event_level = event_level[fourthlead_boostedtau_cond]
					if (not(self.isData)):
						GenPart = GenPart[fourthlead_boostedtau_cond]

					#Fill post 4th leading tau selection entries in skim and N-1 histograms
					n_4thLeadBoostedTau = np.size(event_level.nFatJet)
					#Count Gen leptons (set to nonsence number so if you see this output than you know something went wrong)
					n_tau_4thLeadBoostedTau = -999 
					n_electron_4thLeadBoostedTau = -999
					n_muon_4thLeadBoostedTau = -999 
					if (self.isData):
						w_4thLeadBoostedTau = n_4thLeadBoostedTau 
					else:
						if ("Signal" in dataset):
							w_4thLeadBoostedTau = n_4thLeadBoostedTau
						else:
							w_4thLeadBoostedTau = ak.sum(event_level.event_weight*CrossSec_Weight)
						#Count Gen leptons
						n_tau_4thLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
						n_electron_4thLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
						n_muon_4thLeadBoostedTau = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
					h_CutFlow.fill("4thLeadingBoostedTau",weight=n_4thLeadBoostedTau)

			#Obtain the DBT distributions
		#	h_DBTVar_LeadTau.fill(ak.ravel(boostedtau[:,0].DBT))
		#	h_DBTVar_SubleadTau.fill(ak.ravel(boostedtau[:,1].DBT))
		#	h_DBTVar_ThirdleadTau.fill(ak.ravel(boostedtau[:,2].DBT))
		#	h_DBTVar_FourthleadTau.fill(ak.ravel(boostedtau[:,3].DBT))
			
			h_MVAVar_LeadTau.fill(ak.ravel(boostedtau[:,0].MVA))
			h_MVAVar_SubleadTau.fill(ak.ravel(boostedtau[:,1].MVA))
			h_MVAVar_ThirdleadTau.fill(ak.ravel(boostedtau[:,2].MVA))
			h_MVAVar_FourthleadTau.fill(ak.ravel(boostedtau[:,3].MVA))

			#Append DBT scores to the event level object
			event_level["LeadDBT"] = boostedtau[:,0].DBT
			event_level["SubLeadDBT"] = boostedtau[:,1].DBT
			event_level["ThirdLeadDBT"] = boostedtau[:,2].DBT
			event_level["FourthLeadDBT"] = boostedtau[:,3].DBT

			#Order boosted tau by DBT and add iso ordered taus
			event_level["LeadDBT_ByIso"] = boostedtau[ak.argsort(boostedtau.DBT, ascending=False)][:,0].DBT
			event_level["SubLeadDBT_ByIso"] = boostedtau[ak.argsort(boostedtau.DBT, ascending=False)][:,1].DBT
			event_level["ThirdLeadDBT_ByIso"] = boostedtau[ak.argsort(boostedtau.DBT, ascending=False)][:,2].DBT
			event_level["FourthLeadDBT_ByIso"] = boostedtau[ak.argsort(boostedtau.DBT, ascending=False)][:,3].DBT
			
			#############
			#Find 2 valid tau pairings
			#############
			if (ak.num(event_level.MET_pt,axis=0) > 0): #Iff any events left
				btau_4vec = ak.zip({"t": boostedtau.E, "x": boostedtau.Px, "y": boostedtau.Py, "z": boostedtau.Pz},with_name="Momentum4D")
				lead_btau, btau_others = ak.unzip(ak.cartesian([btau_4vec[:,0], btau_4vec], axis = 1, nested = False))
				deltaR_Arr = ak.values_astype(lead_btau,np.float64).deltaR(ak.values_astype(btau_4vec,np.float64))
				
				#Remove leading tau from consideration
				lead_btau = boostedtau[deltaR_Arr == 0]
				lead_pair_btau = boostedtau[deltaR_Arr != 0]
				#print(deltaR_Arr)
				deltaR_Arr = deltaR_Arr[deltaR_Arr != 0]
				
				#Obtain next leading pair (with topo cut of deltaR < 1)
				lead_pair_btau = lead_pair_btau[deltaR_Arr == ak.min(deltaR_Arr,axis=1)] 
				lead_pair_btau = lead_pair_btau[ak.min(deltaR_Arr,axis=1) < 1]

				#Remove any events with no paired taus 
				boostedtau = boostedtau[ak.min(deltaR_Arr,axis=1) < 1]
				btau_4vec = btau_4vec[ak.min(deltaR_Arr,axis=1) < 1]
				Jet = Jet[ak.min(deltaR_Arr,axis=1) < 1]
				AK8Jet = AK8Jet[ak.min(deltaR_Arr,axis=1) < 1]
				muon = muon[ak.min(deltaR_Arr,axis=1) < 1]
				electron = electron[ak.min(deltaR_Arr,axis=1) < 1]
				event_level = event_level[ak.min(deltaR_Arr,axis=1) < 1]
				if (not(self.isData)):
					GenPart = GenPart[ak.min(deltaR_Arr,axis=1) < 1]
				lead_btau = lead_btau[ak.min(deltaR_Arr,axis=1) < 1]
				#lead_pair_btau = lead_pair_btau[ak.min(deltaR_Arr,axis=1) < 1]

				#Store leading boosted tau and paired boosted tau
				lead_btau_4vec = ak.firsts(ak.zip({"t": lead_btau.E, "x": lead_btau.Px, "y": lead_btau.Py, "z": lead_btau.Pz},with_name="Momentum4D"))
				lead_pair_btau_4vec = ak.firsts(ak.zip({"t": lead_pair_btau.E, "x": lead_pair_btau.Px, "y": lead_pair_btau.Py, "z": lead_pair_btau.Pz},with_name="Momentum4D"))

			#	print("Leading tau pT")
			#	print(lead_btau.pt)
			#	for x in lead_btau.pt:
			#		print(x)
			#	print("Subleading tau pT")
			#	print(lead_pair_btau.pt)
			#	for x in lead_pair_btau.pt:
			#		print(x)

				#Drop first pair of boosted taus form consideration
				rem_btau_req = (ak.values_astype(lead_btau_4vec, np.float64).deltaR(ak.values_astype(btau_4vec, np.float64)) != 0) & (ak.values_astype(lead_pair_btau_4vec, np.float64).deltaR(ak.values_astype(btau_4vec, np.float64)) != 0)
				btau_rem = boostedtau[rem_btau_req]
				
				#Find Second pair
				rem_btau_4vec = ak.zip({"t": btau_rem.E, "x": btau_rem.Px, "y": btau_rem.Py, "z": btau_rem.Pz},with_name="Momentum4D")
				next_lead_btau, rem_btau_others = ak.unzip(ak.cartesian([rem_btau_4vec[:,0], rem_btau_4vec], axis = 1, nested = False))
				deltaR_Arr = ak.values_astype(next_lead_btau,np.float64).deltaR(ak.values_astype(rem_btau_4vec, np.float64))

				next_lead_btau = btau_rem[deltaR_Arr == 0]
				next_lead_pair_btau = btau_rem[deltaR_Arr != 0]
				deltaR_Arr = deltaR_Arr[deltaR_Arr != 0]	
				
				#Obtain next leading pair (with topo cut of deltaR < 1)
				next_lead_pair_btau = next_lead_pair_btau[deltaR_Arr == ak.min(deltaR_Arr,axis=1)] 
				next_lead_pair_btau = next_lead_pair_btau[ak.min(deltaR_Arr,axis=1) < 1]
				
				#Remove any events with no paired taus 
				boostedtau = boostedtau[ak.min(deltaR_Arr,axis=1) < 1]
				btau_4vec = btau_4vec[ak.min(deltaR_Arr,axis=1) < 1]
				Jet = Jet[ak.min(deltaR_Arr,axis=1) < 1]
				AK8Jet = AK8Jet[ak.min(deltaR_Arr,axis=1) < 1]
				muon = muon[ak.min(deltaR_Arr,axis=1) < 1]
				electron = electron[ak.min(deltaR_Arr,axis=1) < 1]
				event_level = event_level[ak.min(deltaR_Arr,axis=1) < 1]
				if (not(self.isData)):
					GenPart = GenPart[ak.min(deltaR_Arr,axis=1) < 1]
				lead_btau = lead_btau[ak.min(deltaR_Arr,axis=1) < 1]
				lead_pair_btau = lead_pair_btau[ak.min(deltaR_Arr,axis=1) < 1]
				next_lead_btau = next_lead_btau[ak.min(deltaR_Arr,axis=1) < 1]
				#next_lead_pair_btau = next_lead_pair_btau[ak.min(deltaR_Arr,axis=1) < 1]

				#Debugging intermediate values
			#	print("Intermediate dR")
			#	for x in ak.ravel(deltaR(lead_btau,next_lead_btau)):
			#		print(x)

			#	#Use the vector delta R values
			#	print("Alternate dR")
			#	for x in lead_btau_4vec.deltaR(lead_pair_btau_4vec):
			#		print(x)

				#Keep only the 2 identified pairs of taus
				boostedtau = ak.concatenate((lead_btau, lead_pair_btau),axis=1)
				boostedtau = ak.concatenate((boostedtau, next_lead_btau),axis=1)
				boostedtau = ak.concatenate((boostedtau, next_lead_pair_btau),axis=1)

				#Memory management
				del deltaR_Arr, rem_btau_req
				del btau_4vec, lead_btau_4vec, lead_pair_btau_4vec, rem_btau_4vec
				del btau_rem, lead_btau, lead_pair_btau, next_lead_btau, next_lead_pair_btau

			#############
			#Selections fromp paired objects
			#############
			n_VisMass = 0
			n_DeltaR = 0
			w_VisMass = 0
			w_DeltaR = 0
			
			#Count Gen leptons (default to nonsence number so if you see this output than you know something went wrong)
			n_tau_VisMass = -999 
			n_electron_VisMass = -999
			n_muon_VisMass = -999 
			n_tau_DeltaR = -999 
			n_electron_DeltaR = -999
			n_muon_DeltaR = -999 
			
			if (not(self.isData)):
				n_tau_VisMass = 0 
				n_electron_VisMass = 0
				n_muon_VisMass = 0 
				n_tau_DeltaR = 0 
				n_electron_DeltaR = 0
				n_muon_DeltaR = 0 
			if (ak.num(event_level.MET_pt,axis=0) > 0): #Only do this if there are any events left
				#Leading and next leading pair 4-vectors
				leading_higgs = ak.zip({
						"x": boostedtau[:,0].Px + boostedtau[:,1].Px,
						"y": boostedtau[:,0].Py + boostedtau[:,1].Py,
						"z": boostedtau[:,0].Pz + boostedtau[:,1].Pz,
						"t": boostedtau[:,0].E + boostedtau[:,1].E
					},with_name="Momentum4D"
				)
					
				nextleading_higgs = ak.zip({
						"x": boostedtau[:,2].Px + boostedtau[:,3].Px,
						"y": boostedtau[:,2].Py + boostedtau[:,3].Py,
						"z": boostedtau[:,2].Pz + boostedtau[:,3].Pz,
						"t": boostedtau[:,2].E + boostedtau[:,3].E
					},with_name="Momentum4D"
				)

				#Visable mass selection
				vis_mass1 = leading_higgs.mass
				vis_mass2 = nextleading_higgs.mass
				vis_mass_cond = (vis_mass1 >= 10) & (vis_mass2 >= 10)

				#Add diTau Masses to histograms
				h_leadDiTauMass.fill(ak.ravel(vis_mass1),weight=ak.ravel(event_level.event_weight*CrossSec_Weight))
				h_subLeadDiTauMass.fill(ak.ravel(vis_mass2),weight=ak.ravel(event_level.event_weight*CrossSec_Weight))
				
				boostedtau = boostedtau[vis_mass_cond]
				AK8Jet = AK8Jet[vis_mass_cond]
				Jet = Jet[vis_mass_cond]
				electron = electron[vis_mass_cond]
				muon = muon[vis_mass_cond]
				event_level = event_level[vis_mass_cond]
				if (not(self.isData)):
					GenPart = GenPart[vis_mass_cond]

				#Apply selections ot higgs objects
				leading_higgs = leading_higgs[vis_mass_cond]
				nextleading_higgs = nextleading_higgs[vis_mass_cond]

				#Fill post visable mass entries in skim and N-1 histograms
				n_VisMass = np.size(event_level.nFatJet)
				if (self.isData):
					w_VisMass = n_VisMass 
				else:
					if ("Signal" in dataset):
						w_VisMass = n_VisMass
					else:
						w_VisMass = ak.sum(event_level.event_weight*CrossSec_Weight)
					#Count Gen leptons
					n_tau_VisMass = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
					n_electron_VisMass = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
					n_muon_VisMass = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
				h_CutFlow.fill("VisMassSelec",weight=n_VisMass)


			if (ak.num(event_level.MET_pt,axis=0) > 0): #Only do this if there are any events left
				#Topology selection
				topo_cond = leading_higgs.deltaR(nextleading_higgs) >= 2
				
				boostedtau = boostedtau[topo_cond]
				AK8Jet = AK8Jet[topo_cond]
				Jet = Jet[topo_cond]
				electron = electron[topo_cond]
				muon = muon[topo_cond]
				event_level = event_level[topo_cond]
				if (not(self.isData)):
					GenPart = GenPart[topo_cond]
				
				#Apply selections to higgs objects
				leading_higgs = leading_higgs[topo_cond]
				nextleading_higgs = nextleading_higgs[topo_cond]
				
				print("!!Testing Di-Higgs Delta R after applying selection (in theory)!!")
				for x in leading_higgs.deltaR(nextleading_higgs):
					if (x < 2):
						print("Invalid delta R")
						print(x)

				#Fill post visable mass entries in skim and N-1 histograms
				n_DeltaR = np.size(event_level.nFatJet)

				if (self.isData):
					w_DeltaR = n_DeltaR 
				else:
					if ("Signal" in dataset):
						w_DeltaR = n_DeltaR
					else:
						w_DeltaR = ak.sum(event_level.event_weight*CrossSec_Weight)
					#Count Gen leptons
					n_tau_DeltaR = ak.sum(ak.num(GenPart[abs(GenPart.id) == 15].id,axis=1))
					n_electron_DeltaR = ak.sum(ak.num(GenPart[abs(GenPart.id) == 11].id,axis=1))
					n_muon_DeltaR = ak.sum(ak.num(GenPart[abs(GenPart.id) == 13].id,axis=1))
				h_CutFlow.fill("Higgs_dR",weight=n_DeltaR)


			#############
			#Z-Multiplicity and b-Jet Multiplicity
			#############
			if (ak.num(event_level.MET_pt,axis=0) > 0): #If there are events left
				#Z Multiplicity function
				def Z_Mult_Function(lepton,lep_flavor): 
					#Make Good muon selection
					if (lep_flavor == "mu"):
						id_cond = muon.IDSelec 
						d0_cond = np.abs(lepton.D0) < 0.045
						dz_cond = np.abs(lepton.Dz) < 0.2
						good_lepton_cond = id_cond & d0_cond & dz_cond
						good_lepton = lepton[good_lepton_cond]
					
					#Make good electron selection
					if (lep_flavor == "ele"):
						cond1 = (np.abs(lepton.SCEta) <= 0.8) & (lepton.IDMVANoIso > 0.837)
						cond2 = ((np.abs(lepton.SCEta) > 0.8) & (np.abs(lepton.SCEta) <= 1.5)) & (electron.IDMVANoIso > 0.715)
						cond3 = (np.abs(lepton.SCEta) >= 1.5) & (electron.IDMVANoIso > 0.357)
						good_lepton_cond = cond1 | cond2 | cond3
						good_lepton = lepton[good_lepton_cond]
					
					#print("Number of lepton filled events before Z-multiplicty building: %d"%ak.num(good_lepton,axis=0))
					Z_Mult = find_Z_Candidates(good_lepton,ak.ArrayBuilder()).snapshot() #Need to add this function to get the mulitplicity function working

					return Z_Mult

				#Apply BJet multiplicity selection
				#Apply pt, eta, loose ID, and deep csv tag cut
				Jet_B = Jet[Jet.pt > 30]
				Jet_B = Jet_B[np.abs(Jet_B.eta) < 2.4]
				#Jet_B = Jet[Jet.DeepCSVTags_b > 0.7527] #Old selectuion using btagCSVV2
				#Jet_B = Jet[Jet.DeepCSVTags_b > 0.4168] 
				#Jet_B = Jet[Jet.DeepCSVTags_b > 0.7665] 
				NumBJets = ak.num(Jet_B[Jet_B.DeepCSVTags_b > 0.7665],axis=1)
				event_level["nBJets"] = NumBJets
				NLooseJets = ak.num(Jet_B[np.bitwise_and(Jet_B.DeepCSVTags_b > 0.1208, Jet_B.DeepCSVTags_b < 0.7665)],axis=1)
				event_level["nBJetsLoose"] = NLooseJets
				
				#Get Z_multiplicity	
				electron_ZMult = Z_Mult_Function(ak.materialize(electron),"ele")
			#	print("Number of events present: %d"%ak.num(electron.pt,axis=0))
				event_level["electron_count"] = ak.num(electron.pt,axis=1)
			#	print("Total Electron Z Multiplicity: %d"%np.sum(electron_ZMult))
			#	print("Total number of electrons: %d"%np.sum(ak.num(electron.pt,axis=1)))
			#	print("Rough Average number of electrons per event: %.3f"%(np.sum(ak.num(electron.pt,axis=1))/ak.num(electron.pt,axis=0)))
				muon_ZMult = Z_Mult_Function(ak.materialize(muon),"mu")
				event_level["muon_count"] = ak.num(muon.pt,axis=1)
			#	print("Total Muon Z Multiplicity: %d"%np.sum(muon_ZMult))
			#	print("Total number of muons: %d"%np.sum(ak.num(muon.pt,axis=1)))
			#	print("Rough Average number of muons per event: %.3f"%(np.sum(ak.num(muon.pt,axis=1))/ak.num(muon.pt,axis=0)))
				event_level["ZMult"] = muon_ZMult + electron_ZMult
				event_level["ZMult_e"] = electron_ZMult
				event_level["ZMult_mu"] = muon_ZMult
			else:
				#print("No BJets")
				event_level["nBJets"] = 0
				event_level["nBJetsLoose"] = 0
				event_level["ZMult"] = 0
				event_level["ZMult_e"] = 0
				event_level["ZMult_mu"] = 0

			#############
			#Get boosted tau pair objects and 4 boosted tau object
			#############
			if (ak.num(event_level.MET_pt,axis=0) > 0):
				#Get pair delta R and delta phi Distributions
				leading_dR_Arr = ak.ravel(deltaR(boostedtau[:,0],boostedtau[:,1]))
				leading_dPhi_Arr = ak.ravel(delta_phi(boostedtau[:,0],boostedtau[:,1]))
				nextleading_dR_Arr = ak.ravel(deltaR(boostedtau[:,2],boostedtau[:,3]))
				nextleading_dPhi_Arr = ak.ravel(delta_phi(boostedtau[:,2],boostedtau[:,3]))

				lead_btau_4Vec = ak.zip({"x": boostedtau[:,0].Px, "y": boostedtau[:,0].Py, "z": boostedtau[:,0].Pz,"t": boostedtau[:,0].E},with_name="Momentum4D")
				leadpair_btau_4Vec = ak.zip({"x": boostedtau[:,1].Px, "y": boostedtau[:,1].Py, "z": boostedtau[:,1].Pz,"t": boostedtau[:,1].E},with_name="Momentum4D") 
				nextlead_btau_4Vec = ak.zip({"x": boostedtau[:,2].Px, "y": boostedtau[:,2].Py, "z": boostedtau[:,2].Pz,"t": boostedtau[:,2].E},with_name="Momentum4D")
				nextleadpair_btau_4Vec = ak.zip({"x": boostedtau[:,3].Px, "y": boostedtau[:,3].Py, "z": boostedtau[:,3].Pz,"t": boostedtau[:,3].E},with_name="Momentum4D") 
				
				#Get the leading Higgs 4-momenta
				PxLeading = boostedtau[:,0].Px + boostedtau[:,1].Px
				PyLeading = boostedtau[:,0].Py + boostedtau[:,1].Py
				PzLeading = boostedtau[:,0].Pz + boostedtau[:,1].Pz
				ELeading = boostedtau[:,0].E + boostedtau[:,1].E
				
				#Get the subleading Higgs 4-momenta
				PxSubLeading = boostedtau[:,2].Px + boostedtau[:,3].Px
				PySubLeading = boostedtau[:,2].Py + boostedtau[:,3].Py
				PzSubLeading = boostedtau[:,2].Pz + boostedtau[:,3].Pz
				ESubLeading = boostedtau[:,2].E + boostedtau[:,3].E

				#Reconstructed Higgs Objects
				Higgs_Leading = ak.zip(
					{
						"Px" : ak.from_iter(PxLeading),
						"Py" : ak.from_iter(PyLeading),
						"Pz" : ak.from_iter(PzLeading),
						"E" : ak.from_iter(ELeading)
					}
				)
				alt_Higgs_Leading = ak.zip({"x": PxLeading, "y": PyLeading, "z": PzLeading, "t": ELeading},with_name="Momentum4D")
				Higgs_Leading["phi"] = ak.from_iter(np.arctan2(Higgs_Leading.Py,Higgs_Leading.Px))
				Higgs_Leading["eta"] = ak.from_iter(np.arcsinh(Higgs_Leading.Pz/np.sqrt(Higgs_Leading.Px**2 + Higgs_Leading.Py**2)))
				Higgs_NextLeading = ak.zip(
					{
						"Px" : ak.from_iter(PxSubLeading),
						"Py" : ak.from_iter(PySubLeading),
						"Pz" : ak.from_iter(PzSubLeading),
						"E" : ak.from_iter(ESubLeading)
					}
				)
				alt_Higgs_SubLeading = ak.zip({"x": PxSubLeading, "y": PySubLeading, "z": PzSubLeading, "t": ESubLeading},with_name="Momentum4D")
				Higgs_NextLeading["phi"] = ak.from_iter(np.arctan2(Higgs_NextLeading.Py,Higgs_NextLeading.Px))
				Higgs_NextLeading["eta"] = ak.from_iter(np.arcsinh(Higgs_NextLeading.Pz/np.sqrt(Higgs_NextLeading.Px**2 + Higgs_NextLeading.Py**2)))
				
				
			#	ditau_lead = ak.ravel(lead_btau_4Vec.deltaphi(leadpair_btau_4Vec))
			#	ditau_next = ak.ravel(nextlead_btau_4Vec.deltaphi(nextleadpair_btau_4Vec))
			#	for i in range(ak.num(Higgs_NextLeading.phi,axis=0)):
			#		#Compare di-tau phi and higgs phi
			#		if (ditau_lead[i] == Higgs_Leading[i].phi):
			#			print("Event %d"%i)
			#			print("!!Leading ditau delta phi and Leading Higgs Phi the same!!")
			#			print(ditau_lead[i])
			#		if (ditau_next[i] == Higgs_NextLeading[i].phi):
			#			print("Event %d"%i)
			#			print("!!Leading ditau delta phi and Leading Higgs Phi the same!!")
			#			print(ditau_lead[i])


				#Reconstructed Radion
				Radion_Reco = ak.zip(
						{
							"Px": Higgs_Leading.Px + Higgs_NextLeading.Px,
							"Py": Higgs_Leading.Py + Higgs_NextLeading.Py,
							"Pz": Higgs_Leading.Pz + Higgs_NextLeading.Pz,
							"E": Higgs_Leading.E + Higgs_NextLeading.E,
						}
				)
				#Radion_4Vec = vector.LorentzVectov(ak.zip({"t": Radion_Reco.E,"x": Radion_Reco.Px,"y": Radion_Reco.Py,"z": Radion_Reco.Pz},with_name="LorentzVector"))
				Radion_4Vec = ak.zip({"t": Radion_Reco.E,"x": Radion_Reco.Px,"y": Radion_Reco.Py,"z": Radion_Reco.Pz},with_name="Momentum4D")
				Radion_Reco["phi"] = ak.from_iter(np.arctan2(Radion_Reco.Py,Radion_Reco.Px))
				Radion_Reco["eta"] = Radion_4Vec.eta #ak.from_iter(np.arcsinh(Radion_Reco.Pz)/np.sqrt(Radion_Reco.Px**2 + Radion_Reco.Py**2 + Radion_Reco.Pz**2))
				event_level["Radion_Charge"] = boostedtau[:,0].charge + boostedtau[:,1].charge + boostedtau[:,2].charge + boostedtau[:,3].charge
				event_level["LeadingPair_Charge"] = boostedtau[:,0].charge + boostedtau[:,1].charge
				event_level["SubleadingPair_Charge"] = boostedtau[:,2].charge + boostedtau[:,3].charge
				
			#	print("!!Looking at the old higgs object dR again!!")
			#	for x in leading_higgs.deltaR(nextleading_higgs):
			#		if (x < 2):
			#			print("Invalid delta R")
			#			print(x)
			#	
			#	print("!!Calculation of dR using only vector objects and methods (that I didn't write)!!")
			#	for x in alt_Higgs_Leading.deltaR(alt_Higgs_SubLeading):
			#		if (x < 2):
			#			print("Invalid delta R")
			#		print(x)

				if (len(Higgs_Leading.eta) != 0):
					#print("Mass Reconstructed")
					diHiggs_dR_Arr = ak.ravel(deltaR(Higgs_Leading,Higgs_NextLeading))
					LeadingHiggs_mass_Arr = ak.ravel(single_mass(Higgs_Leading))	
					SubLeadingHiggs_mass_Arr = ak.ravel(single_mass(Higgs_NextLeading))
				
					#Obtain delta R between each Higgs and the radion
					leadingHiggs_Rad_dR = ak.ravel(deltaR(Higgs_Leading,Radion_Reco))
					subleadingHiggs_Rad_dR = ak.ravel(deltaR(Higgs_NextLeading,Radion_Reco))
				
					#Obtain Delta phi between MET and Each Higgs
					leadingHiggs_MET_dPhi_Arr = ak.ravel(MET_delta_phi(Higgs_Leading,event_level))
					subleadingHiggs_MET_dPhi_Arr = ak.ravel(MET_delta_phi(Higgs_NextLeading,event_level))
				else:
					#print("Mass Not Reconstructed")
					diHiggs_dR_Arr = np.array([])
					LeadingHiggs_mass_Arr = np.array([])
					SubLeadingHiggs_mass_Arr = np.array([])
					leadingHiggs_Rad_dR = np.array([])
					subleadingHiggs_Rad_dR = np.array([])
					leadingHiggs_MET_dPhi_Arr = np.array([])
					subleadingHiggs_MET_dPhi_Arr = np.array([])

				#Fill Higgs Delta Phi
				phi_leading = np.arctan2(PyLeading,PxLeading)
				phi_subleading = np.arctan2(PySubLeading,PxSubLeading)
				Higgs_DeltaPhi_Arr = ak.ravel((phi_leading - phi_subleading + np.pi) % (2 * np.pi) - np.pi)
				radionPT_HiggsReco = np.sqrt((PxLeading + PxSubLeading)**2 + (PyLeading + PySubLeading)**2)
				radionPT_Arr = ak.ravel(radionPT_HiggsReco)

				#Obtain delat Phi between MET and Radion
				radionMET_dPhi = ak.ravel(MET_delta_phi(Radion_Reco,event_level))

				FourTau_Mass_Arr = four_mass([boostedtau[:,0],boostedtau[:,1],boostedtau[:,2],boostedtau[:,3]])

			#############
			#Store Parquet Files
			############
			if (ak.num(event_level.HT,axis=0) > 0):
				var_nn = ak.zip( #Variables to be exported to .parquet file
					{
						"radion_pt": radionPT_Arr,
						"vis_mass": LeadingHiggs_mass_Arr,
						"vis_mass2": SubLeadingHiggs_mass_Arr,
						"radion_eta": Radion_Reco.eta,
						"higgs1_dr": leading_dR_Arr,
						"higgs2_dr": nextleading_dR_Arr,
						#"dphi_H1": phi_leading,
						"dphi_H1": ak.ravel(lead_btau_4Vec.deltaphi(leadpair_btau_4Vec)),
						#"dphi_H2": phi_subleading,
						"dphi_H2": ak.ravel(nextlead_btau_4Vec.deltaphi(nextleadpair_btau_4Vec)),
						"dphi_H1_MET": leadingHiggs_MET_dPhi_Arr,
						"dphi_H2_MET": subleadingHiggs_MET_dPhi_Arr,
						"dr_HH": diHiggs_dR_Arr, 
						"dphi_HH": Higgs_DeltaPhi_Arr,
						"dr_H1_Rad": leadingHiggs_Rad_dR,
						"dr_H2_Rad": subleadingHiggs_Rad_dR,
						"dphi_rad_MET": radionMET_dPhi,
						"H1OS": event_level.LeadingPair_Charge,
						"H2OS": event_level.SubleadingPair_Charge,
						"ZMult": ak.ravel(event_level.ZMult), 
						"numBJet": event_level.nBJets,
						"RecoRadion_Mass": FourTau_Mass_Arr,
						"LeadingTau_pT": boostedtau[:,0].pt,
						"weight": event_level.event_weight*CrossSec_Weight,
					}
				)
				#Save parquet files
				#file_path = "root://cmsxrootd.hep.wisc.edu//store/user/twnelson/HH4Tau_EtAl/Parquet_Files/2018/"
				file_path = "root://cmsxrootd.hep.wisc.edu//store/user/twnelson/HH4Tau_EtAl/Parquet_Files/2018/" + self.parquet_loc
				#file_path = "/hdfs/store/user/twnelson/HH4Tau_EtAl/Parquet_Files/" + str(self.year) + "/"
				#file_path = "root://cmsxrootd.hep.wisc.edu//" + file_path[6:]
				#file_path = f'/nfs_scratch/twnelson/Parquet_Files/{self.year}/'
				#file_path = f'/nfs_scratch/twnelson/Parquet_Files/{self.year}/'
				#file_path = '/nfs_scratch/twnelson/Parquet_Files/2018/'
				#file_path = ""
				#file_path = "~/Analysis/BoostedTau/ControlPlots/BoostedHiggs4TauAnalysis/ControlPlots/Processors/"
				print("==================Metadata Crap==================")
				print(events.metadata['fileuuid'])
				print(events.metadata['entrystart'])
				print(events.metadata['entrystop'])

				file_name = dataset + "_" + events.metadata['fileuuid'] + "_BoostedTau.parquet"
				#if ():
				ak.to_parquet(var_nn,file_path  + "/" + file_name)

			
			#############
			#Fill histograms
			#############
			lead_pt_mean, sublead_pt_mean, third_pt_mean, fourth_pt_mean = 0,0,0,0
			lead_pt = ak.Array([])
			sublead_pt = ak.Array([])
			third_pt = ak.Array([])
			fourth_pt = ak.Array([])
			if (ak.num(event_level.HT,axis=0) > 0):
				for region in region_array:
					print("!!==================Region==================!!")
					print(region)
					if (region == "ZCR"):
						region_cond = (event_level.ZMult >= 1) & (event_level.nBJets < 1) # & (event_level.nBJetsLoose < 1)
					elif (region == "TCR"):
						region_cond = (event_level.ZMult) < 1 & (event_level.nBJets >= 1)
					elif (region == "NotTCR"):
						region_cond = (event_level.nBJets < 1) & (event_level.nBJetsLoose < 1)
					elif (region == "FakeCR"):
						region_cond = ((event_level.ZMult < 1) & (event_level.nBJets < 1)) & ((event_level.LeadingPair_Charge != 0) | (event_level.SubleadingPair_Charge != 0))
					elif (region == "NotZCR"):
						region_cond = (event_level.ZMult < 1) & (event_level.nBJets < 1) & (event_level.nBJetsLoose < 1)
					elif (region == "TightTCR"):
						region_cond = event_level.nBJets >= 1
					elif (region == "LooseTCR"):
						region_cond = (event_level.nBJets < 1) & (event_level.nBJetsLoose >= 1)
					elif (region == "Signal"):
						region_cond = ((event_level.ZMult < 1) & (event_level.nBJets < 1)) & ((event_level.LeadingPair_Charge != 0) & (event_level.SubleadingPair_Charge != 0))
					else:
						region_cond = ak.ones_like(event_level.event_num) == 1
				
					#Gen Level Histgograms
				#	if (not(self.isData)):
				#		h_Gen_X_Mass.fill(ak.ravel(event_level[ak.ravel(region_cond)].GenReco_Rad_Mass),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
				#		h_Gen_DiHiggs_Mass.fill(ak.ravel(event_level[ak.ravel(region_cond)].GenDi_Higgs_Mass),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
				#		print(ak.num(ak.ravel(event_level[ak.ravel(region_cond)].Gen_4Tau_Mass),axis=0))
				#		print(ak.num(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),axis=0))
				#		h_Gen_FourTau_Mass.fill(ak.ravel(event_level[ak.ravel(region_cond)].Gen_4Tau_Mass),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
						

                        
					#Boosted Taus
					if (self.nBoostedTau_Selec >= 1):
						h_Leadingboostedtau_pT_Trigger.fill(ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,0].pt),weight=ak.ravel(event_level[ak.ravel(region_cond)][ak.num(boostedtau[ak.ravel(region_cond)],axis=1) >= self.nBoostedTau_Selec].event_weight*CrossSec_Weight), region = region)
						if (region == "All" and ak.num(boostedtau.pt,axis=0) > 0):
							lead_pt = ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,0].pt)

					if (self.nBoostedTau_Selec >= 2):
						h_Subleadingboostedtau_pT_Trigger.fill(ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,1].pt),weight=ak.ravel(event_level[ak.ravel(region_cond)][ak.num(boostedtau[ak.ravel(region_cond)],axis=1) >= self.nBoostedTau_Selec].event_weight*CrossSec_Weight), region = region)
						if (region == "All" and ak.num(boostedtau.pt,axis=0) > 0):
							sublead_pt = ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,1].pt)
					
					if (self.nBoostedTau_Selec >= 3):
						h_Thirdleadingboostedtau_pT_Trigger.fill(ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,2].pt),weight=ak.ravel(event_level[ak.ravel(region_cond)][ak.num(boostedtau[ak.ravel(region_cond)],axis=1) >= self.nBoostedTau_Selec].event_weight*CrossSec_Weight), region = region)
						if (region == "All" and ak.num(boostedtau.pt,axis=0) > 0):
							third_pt = ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,2].pt)
					
					if (self.nBoostedTau_Selec >= 4):
						h_Fourthleadingboostedtau_pT_Trigger.fill(ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,3].pt),weight=ak.ravel(event_level[ak.ravel(region_cond)][ak.num(boostedtau[ak.ravel(region_cond)],axis=1) >= self.nBoostedTau_Selec].event_weight*CrossSec_Weight), region = region)
						if (region == "All" and ak.num(boostedtau.pt,axis=0) > 0):
							fourth_pt = ak.ravel(boostedtau[ak.argsort(boostedtau.pt,axis=1,ascending=False)][ak.ravel(region_cond)][:,3].pt)
					
					h_boostedtau_eta_Trigger.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].eta),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].eta))[0]), region = region)
					h_boostedtau_phi_Trigger.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].phi),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].phi))[0]), region = region)
					h_boostedtau_raw_iso_Trigger.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].iso),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].iso))[0]), region = region)

					#Electrons
					h_electron_pT_Trigger.fill(ak.ravel(electron[ak.ravel(region_cond)].pt),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(electron[ak.ravel(region_cond)].pt))[0]), region = region)
					#h_Leadingelectron_pT_Trigger.fill(ak.ravel(ak.firsts(electron[ak.ravel(region_cond)].pt)),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_electron_eta_Trigger.fill(ak.ravel(electron[ak.ravel(region_cond)].eta),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(electron[ak.ravel(region_cond)].eta))[0]), region = region)
					h_electron_phi_Trigger.fill(ak.ravel(electron[ak.ravel(region_cond)].phi),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(electron[ak.ravel(region_cond)].phi))[0]), region = region)
					
					#Muons
					h_muon_pT_Trigger.fill(ak.ravel(muon[ak.ravel(region_cond)].pt),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(muon[ak.ravel(region_cond)].pt))[0]), region = region)
					h_muon_eta_Trigger.fill(ak.ravel(muon[ak.ravel(region_cond)].eta),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(muon[ak.ravel(region_cond)].eta))[0]), region = region)
					#h_Leadingmuon_eta_Trigger.fill(ak.ravel(ak.firsts(muon[region_cond].eta)),weight=ak.ravel(event_level[region_cond].event_weight*CrossSec_Weight), region = region)
					h_muon_phi_Trigger.fill(ak.ravel(muon[ak.ravel(region_cond)].phi),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(muon[ak.ravel(region_cond)].phi))[0]), region = region)

					#Jets 
					h_Jet_pT_Trigger.fill(ak.ravel(Jet[ak.ravel(region_cond)].pt),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(Jet[ak.ravel(region_cond)].pt))[0]), region = region)
					#h_LeadingJet_pT_Trigger.fill(ak.ravel(Jet[ak.ravel(region_cond)][ak.num(Jet[ak.ravel(region_cond)],axis=1) > 0][:,0].pt),weight=ak.ravel(event_level[ak.ravel(region_cond)][ak.num(Jet[ak.ravel(region_cond)],axis=1) > 0].event_weight[ak.ravel(region_cond)]*CrossSec_Weight), region = region)
					h_Jet_eta_Trigger.fill(ak.ravel(Jet[ak.ravel(region_cond)].eta),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(Jet[ak.ravel(region_cond)].eta))[0]), region = region)
					h_Jet_phi_Trigger.fill(ak.ravel(Jet[ak.ravel(region_cond)].phi),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(Jet[ak.ravel(region_cond)].phi))[0]), region = region)
					
					#AK8/Fat Jets
					h_AK8Jet_pT_Trigger.fill(ak.ravel(AK8Jet[ak.ravel(region_cond)].pt),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(AK8Jet[ak.ravel(region_cond)].pt))[0]), region = region)
					#h_LeadingAK8Jet_pT_Trigger.fill(ak.ravel(ak.firsts(AK8Jet[ak.ravel(region_cond)].pt)),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_AK8Jet_eta_Trigger.fill(ak.ravel(AK8Jet[ak.ravel(region_cond)].eta),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(AK8Jet[ak.ravel(region_cond)].eta))[0]), region = region)
					h_AK8Jet_phi_Trigger.fill(ak.ravel(AK8Jet[ak.ravel(region_cond)].phi),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(AK8Jet[ak.ravel(region_cond)].phi))[0]), region = region)
					h_nAK8Jet_Trigger.fill(ak.ravel(event_level[ak.ravel(region_cond)].nFatJet),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)

					#Store MET, HT and MHT
					h_MET_Trigger.fill(ak.ravel(event_level[ak.ravel(region_cond)].MET_pt),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_HT_Trigger.fill(ak.ravel(event_level[ak.ravel(region_cond)].HT),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_MHT_Trigger.fill(ak.ravel(event_level[ak.ravel(region_cond)].MHT),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)

					#Store Z and BJet Mupltiplcity
					h_ZMult.fill(ak.ravel(event_level[ak.ravel(region_cond)].ZMult),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_bJetMult.fill(ak.ravel(event_level[ak.ravel(region_cond)].nBJets),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_ZMultElec.fill(ak.ravel(event_level[ak.ravel(region_cond)].ZMult_e),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
					h_ZMultMuon.fill(ak.ravel(event_level[ak.ravel(region_cond)].ZMult_mu),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)

					#Store electron and muon counts
					h_Electron_Count.fill(ak.ravel(event_level[ak.ravel(region_cond)].electron_count),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_Muon_Count.fill(ak.ravel(event_level[ak.ravel(region_cond)].muon_count),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)

					#Store DBT and MVA
					h_DBTVar_FinalSelec_Full.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].DBT),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].DBT))[0]), region = region)
					h_MVAVar_FinalSelec_Full.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].MVA),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].MVA))[0]), region = region)
					h_DBTVar_FinalSelec.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].DBT),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].DBT))[0]), region = region)
					h_MVAVar_FinalSelec.fill(ak.ravel(boostedtau[ak.ravel(region_cond)].MVA),weight=ak.ravel(ak.broadcast_arrays(ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),ak.ones_like(boostedtau[ak.ravel(region_cond)].MVA))[0]), region = region)

					h_DBTVar_LeadTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].LeadDBT),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_DBTVar_SubleadTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].SubLeadDBT),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_DBTVar_ThirdleadTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].ThirdLeadDBT),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_DBTVar_FourthleadTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].FourthLeadDBT),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					
					#DBT ordered histograms
					h_DBTVar_LeadIsoTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].LeadDBT_ByIso),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_DBTVar_SubleadIsoTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].SubLeadDBT_ByIso),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_DBTVar_ThirdleadIsoTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].ThirdLeadDBT_ByIso),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
					h_DBTVar_FourthleadIsoTau.fill(ak.ravel(event_level[ak.ravel(region_cond)].FourthLeadDBT_ByIso),weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight),region=region)
                    
					
					if (ak.num(event_level.HT, axis=0) > 0):
						#Store Di-boosted tau delta R
						h_leading_boostedtau_deltaR.fill(leading_dR_Arr[ak.ravel(region_cond)], weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
						h_nextleading_boostedtau_deltaR.fill(nextleading_dR_Arr[ak.ravel(region_cond)], weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)

						#Store di-tau charges
						h_leading_Charge.fill(event_level.LeadingPair_Charge[ak.ravel(region_cond)], weight = ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
						h_nextleading_Charge.fill(event_level.SubleadingPair_Charge[ak.ravel(region_cond)], weight = ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)

						#Four Mass
						h_FourTau_Mass.fill(FourTau_Mass_Arr[ak.ravel(region_cond)], weight=ak.ravel(event_level[ak.ravel(region_cond)].event_weight*CrossSec_Weight), region = region)
			
			return{
				dataset: {
					#"Weight": CrossSec_Weight,
					"Weight_Val": CrossSec_Weight,
					"Weight": ak.to_list(event_level.event_weight*CrossSec_Weight), 
					"Event_Count": np.sum(ak.to_list(event_level.event_weight*CrossSec_Weight)),
					"n_Skim": n_Skim,
					"n_LeadBoostedTau": n_LeadBoostedTau,
					"n_SubLeadBoostedTau": n_SubLeadBoostedTau,
					"n_3rdLeadBoostedTau": n_3rdLeadBoostedTau,
					"n_4thLeadBoostedTau": n_4thLeadBoostedTau,
					"n_Trigger": n_Trigger,
					"n_VisMass": n_VisMass,
					"n_Higgs_dR": n_DeltaR,
					
                    #Boosted tau pt arrays 
					"Lead_pt": ak.to_list(lead_pt),
					"SubLead_pt":ak.to_list(sublead_pt),
					"Third_pt": ak.to_list(third_pt),
					"Fourth_pt": ak.to_list(fourth_pt),
					
					"w_Skim": w_Skim,
					"w_LeadBoostedTau": w_LeadBoostedTau,
					"w_SubLeadBoostedTau": w_SubLeadBoostedTau,
					"w_3rdLeadBoostedTau": w_3rdLeadBoostedTau,
					"w_4thLeadBoostedTau": w_4thLeadBoostedTau,
					"w_Trigger": w_Trigger,
					"w_VisMass": w_VisMass,
					"w_Higgs_dR": w_DeltaR,

					#MVA and DBT Histograms
					"DBT_Skim": h_DBTVar,
					"MVA_Skim": h_MVAVar,
					
					"DBT_Trigger": h_DBTVar_Trigger,
					"MVA_Trigger": h_MVAVar_Trigger,
					"DBT_LeadTau": h_DBTVar_LeadTau,
					"MVA_LeadTau": h_MVAVar_LeadTau,
					"DBT_SubleadTau": h_DBTVar_SubleadTau,
					"MVA_SubleadTau": h_MVAVar_SubleadTau,
					"DBT_ThirdleadTau": h_DBTVar_ThirdleadTau,
					"MVA_ThirdleadTau": h_MVAVar_ThirdleadTau,
					"DBT_FourthleadTau": h_DBTVar_FourthleadTau,
					"MVA_FourthleadTau": h_MVAVar_FourthleadTau,
					
					#Histograms of DBT scores ordered by isolation 
					"DBT_LeadIsoTau": h_DBTVar_LeadIsoTau,
					"DBT_SubleadIsoTau": h_DBTVar_SubleadIsoTau,
					"DBT_ThirdleadIsoTau": h_DBTVar_ThirdleadIsoTau,
					"DBT_FourthleadIsoTau": h_DBTVar_FourthleadIsoTau,

                    #Isolaiton Variables to be plotted
                    "DBT_FullDist": h_DBTVar_FinalSelec_Full,
                    "MVA_FullDist": h_MVAVar_FinalSelec_Full,
                    "DBT_Dist": h_DBTVar_FinalSelec,
                    "MVA_Dist": h_MVAVar_FinalSelec,
					
					#Boosted Tau kineamtic distirubtions
					"boostedtau_pt_Trigg": h_boostedtau_pT_Trigger,
					"Leadingboostedtau_pt_Trigg": h_Leadingboostedtau_pT_Trigger,
					"Subleadingboostedtau_pt_Trigg": h_Subleadingboostedtau_pT_Trigger,
					"Thirdleadingboostedtau_pt_Trigg": h_Thirdleadingboostedtau_pT_Trigger,
					"Fourthleadingboostedtau_pt_Trigg": h_Fourthleadingboostedtau_pT_Trigger,
					"boostedtau_eta_Trigg": h_boostedtau_eta_Trigger,
					"boostedtau_phi_Trigg": h_boostedtau_phi_Trigger,
					"boostedtau_iso_Trigg": h_boostedtau_raw_iso_Trigger,
					
					#Electron kineamtic distirubtions
					"electron_pt_Trigg": h_electron_pT_Trigger,
					"Leadingelectron_pt_Trigg": h_Leadingelectron_pT_Trigger,
					"electron_eta_Trigg": h_electron_eta_Trigger,
					"electron_phi_Trigg": h_electron_phi_Trigger,
					
					#Muon kineamtic distirubtions
					"muon_pt_Trigg": h_muon_pT_Trigger,
					"Leadingmuon_pt_Trigg": h_Leadingmuon_pT_Trigger,
					"muon_eta_Trigg": h_muon_eta_Trigger,
					"Leadingmuon_eta_Trigg": h_Leadingmuon_eta_Trigger,
					"muon_phi_Trigg": h_muon_phi_Trigger,
					
					#Jet kineamtic distirubtions
					"Jet_pt_Trigg": h_Jet_pT_Trigger,
					"Jet_eta_Trigg": h_Jet_eta_Trigger,
					"Jet_phi_Trigg": h_Jet_phi_Trigger,
					
					#AK8Jet kineamtic distirubtions
					"AK8Jet_pt_Trigg": h_AK8Jet_pT_Trigger,
					"LeadingAK8Jet_pt_Trigg": h_LeadingAK8Jet_pT_Trigger,
					"AK8Jet_eta_Trigg": h_AK8Jet_eta_Trigger,
					"AK8Jet_phi_Trigg": h_AK8Jet_phi_Trigger,
					"nAK8Jet_Trigg": h_nAK8Jet_Trigger, 
					
					#Print MET
					"MET": h_MET_Trigger,
					"HT": h_HT_Trigger,
					"MHT": h_MHT_Trigger,

					#Store the Mini Cutflow and N-1 Table 
					"Mini_Cutflow": h_CutFlow,

					#Multiplicites
					"ZMult": h_ZMult,
					"bJetMult": h_bJetMult,
					"ZMultElec": h_ZMultElec,
					"ZMultMuon": h_ZMultMuon,

					#Lepton Counts
					"ElectronCount": h_Electron_Count,
					"MuonCount": h_Muon_Count,

					#Pair Delta Rs
					"LeadingPair_dR": h_leading_boostedtau_deltaR,
					"NextLeadingPair_dR": h_nextleading_boostedtau_deltaR,
					"FourTauMass": h_FourTau_Mass,
					"LeadingPairCharge": h_leading_Charge,
					"NextleadingPairCharge": h_nextleading_Charge,

					#DiTau Mass and tau eta prior to respective selections
					"BoostedTau_eta_PreSelec": h_boostedtau_eta_PreSelections,
					"LeadingDiTauMass_PreSelec": h_leadDiTauMass,
					"SubLeadingDiTauMass_PreSelec": h_subLeadDiTauMass,

					#Gen Level information
					"n_GenTau_Skim": n_tau_Skim,
					"n_GenEle_Skim": n_electron_Skim,
					"n_GenMu_Skim": n_muon_Skim,
					
					"n_GenTau_Trigger": n_tau_Trigger,
					"n_GenEle_Trigger": n_electron_Trigger,
					"n_GenMu_Trigger": n_muon_Trigger,
					
					"n_GenTau_LeadBoostedTau": n_tau_LeadBoostedTau,
					"n_GenEle_LeadBoostedTau": n_electron_LeadBoostedTau,
					"n_GenMu_LeadBoostedTau": n_muon_LeadBoostedTau,
					
					"n_GenTau_SubLeadBoostedTau": n_tau_SubLeadBoostedTau,
					"n_GenEle_SubLeadBoostedTau": n_electron_SubLeadBoostedTau,
					"n_GenMu_SubLeadBoostedTau": n_muon_SubLeadBoostedTau,
					
					"n_GenTau_3rdLeadBoostedTau": n_tau_3rdLeadBoostedTau,
					"n_GenEle_3rdLeadBoostedTau": n_electron_3rdLeadBoostedTau,
					"n_GenMu_3rdLeadBoostedTau": n_muon_3rdLeadBoostedTau,
					
					"n_GenTau_4thLeadBoostedTau": n_tau_4thLeadBoostedTau,
					"n_GenEle_4thLeadBoostedTau": n_electron_4thLeadBoostedTau,
					"n_GenMu_4thLeadBoostedTau": n_muon_4thLeadBoostedTau,
					
					"n_GenTau_VisMass": n_tau_VisMass,
					"n_GenEle_VisMass": n_electron_VisMass,
					"n_GenMu_VisMass": n_muon_VisMass,
					
					"n_GenTau_DeltaR": n_tau_DeltaR,
					"n_GenEle_DeltaR": n_electron_DeltaR,
					"n_GenMu_DeltaR": n_muon_DeltaR,

					#Gen Distributions
				#	"h_Gen_X_Mass": h_Gen_X_Mass,
				#	"h_Gen_DiHiggs_Mass": h_Gen_DiHiggs_Mass,
				#	"h_Gen_4Tau_Mass": h_Gen_FourTau_Mass,

				}
			}
		except Exception as err:
			raise ValueError(f"Here is (hopefully) a more useful error message: {err}")

	def postprocess(self, accumulator):
		return accumulator
