import awkward as ak
import uproot
import hist
from hist import intervals
import matplotlib.pyplot as plt
import numpy as np
import mplhep as hep
import coffea
import socket
from coffea import processor, nanoevents
from coffea.nanoevents import BaseSchema
from coffea import util
from math import pi
import numba 
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
import os
import time
import datetime
from distributed import Client
from dask_jobqueue import HTCondorCluster
import csv
import glob
import json
from Processors import FourTauAnalysisProcessor as AnalysisProcessor
import Corrections
import cowtools.jobqueue
import cloudpickle
import argparse
import sys

#import warnings
#warnings.filterwarnings("error")


#X509 function (for HTC)
def move_X509():
	try:
		_x509_localpath = (
			[
				line
				for line in os.popen("voms-proxy-info").read().split("\n")
				if line.startswith("path")
			][0]
			.split(":")[-1]
			.strip()
		)
	except Exception as err:
		raise RuntimeError(
			"x509 proxy could not be parsed, try creating it with 'voms-proxy-init'"
		) from err
	_x509_path = f'/scratch/{os.environ["USER"]}/{_x509_localpath.split("/")[-1]}'
	os.system(f"cp {_x509_localpath} {_x509_path}")
	return os.path.basename(_x509_localpath)

#Command line arguements
parse = argparse.ArgumentParser()
parse.add_argument("--RunLocal", action="store_false", help = "Run Locally")
parse.add_argument("-year", "--Year", help = "Input Year")
args = parse.parse_args()

if __name__ == "__main__":
	#Handle Command line inputs
	#run_on_condor = parse.RunOnHTC
	if args.RunLocal:
		run_on_condor = True
	else:
		run_on_condor = False

	valid_years = ["2016", "2018"]
	
	if args.Year in valid_years:
		in_year = args.Year
	else:
		print("Invalid year (" + args.Year + ") passed")
		sys.exit()
		#return None

	#Condor related stuff
	run_on_condor = True
	os.environ["CONDOR_CONFIG"] = "/etc/condor/condor_config"
	
	if (run_on_condor):
		print("Run on Condor")
		#Xrootd setup
		_x509_path = move_X509()
		print(f"x509 path: {_x509_path}")
		htc_log_err_dir = "/scratch/twnelson/ControlPlot_HTC/Run_" + str(time.localtime()[0]) + "_" + str(time.localtime()[1]) + "_" + str(time.localtime()[2]) + "_" + str(time.localtime()[3]) + f".{time.localtime()[4]:02d}"
		os.makedirs(htc_log_err_dir)

		cluster = HTCondorCluster(
				cores=1,
				memory="6 GB",
				disk="4 GB",
				death_timeout = '60',
				#python = "/usr/local/bin/python3",
				job_extra_directives={
					"+JobFlavour": '"tomorrow"',
					"log": "dask_job_output.$(PROCESS).$(CLUSTER).log",
					"output": "dask_job_output.$(PROCESS).$(CLUSTER).out",
					"error": "dask_job_output.$(PROCESS).$(CLUSTER).err",
					"should_transfer_files": "yes",
					"when_to_transfer_ouput": "ON_EXIT_OR_EVICT",
					"transfer_executable": "false",
					"Requirements": "HasSingularityJobStart",
					"container_image": "/cvmfs/unpacked.cern.ch/registry.hub.docker.com/coffeateam/coffea-dask-almalinux9:" + coffea.__version__ + "-py3.12",
					"InitialDir": f'/scratch/{os.environ["USER"]}',
					'transfer_input_files': f'{os.environ["PWD"]}, {_x509_path}',

				},
				job_script_prologue = [
					"export XRD_RUNFORKHANDLER=1",
					f"export X509_USER_PROXY={_x509_path}",
				]
		)
		cluster.adapt(minimum=1, maximum=500)

	#	cluster = cowtools.jobqueue.GetCondorClient(
	#					memory = "4 GB",
	#					disk = "2 GB",
	#					max_workers=500,
	#					container_image = "/cvmfs/unpacked.cern.ch/registry.hub.docker.com/coffeateam/coffea-dask-cc7:latest-py3.10"
	#				)

		runner = processor.Runner(
			executor = processor.DaskExecutor(client=Client(cluster),status=False),
			#executor = processor.DaskExecutor(client=cluster,status=False),
			schema=BaseSchema,
			skipbadfiles=True,
			xrootdtimeout=1000,
			#chunksize=500000,
			#maxchunks = 1
		)

		#Pass modules to HTC
		cloudpickle.register_pickle_by_value(AnalysisProcessor)
		cloudpickle.register_pickle_by_value(Corrections)
		#cloudpickle.register_pickle_by_value(Data)
		#cloudpickle.register_pickle_by_value(Corrections.kFactor)
		#cloudpickle.register_pickle_by_value(Corrections.PU_Reweighting)
	
	else: #Iterative runner
		print("Run Iteratively")
		runner = processor.Runner(executor = processor.IterativeExecutor(), schema=BaseSchema)

	#Diretory for files
	Skimmed_4tau_loc_MC_DBT = "/hdfs/store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/MC_DBT_Skims/"
	Skimmed_4tau_loc_Data_DBT = "/hdfs/store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/Data/DBT_Skims/"
	Skimmed_4tau_loc_Data = "/hdfs/store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/Data/"
	Skimmed_4tau_loc_MC = "/hdfs/store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/MC/"

	#Make full arrays of single Muon data
	SingleMu_2018A = glob.glob(Skimmed_4tau_loc_Data + "SingleMu_Run2018A_27September26_1644_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	SingleMu_2018B = glob.glob(Skimmed_4tau_loc_Data + "SingleMu_Run2018B_27September26_1627_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	SingleMu_2018C = glob.glob(Skimmed_4tau_loc_Data + "SingleMu_Run2018C_27September26_1637_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	SingleMu_2018D = glob.glob(Skimmed_4tau_loc_Data + "SingleMu_Run2018D_27September26_1704_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 	
	JetHT_2018A = glob.glob(Skimmed_4tau_loc_Data + "JetHT_Run2018A_26September26_2136_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	JetHT_2018B = glob.glob(Skimmed_4tau_loc_Data + "JetHT_Run2018B_28September26_1546_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	JetHT_2018C = glob.glob(Skimmed_4tau_loc_Data + "JetHT_Run2018C_28September26_1555_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	JetHT_2018D = glob.glob(Skimmed_4tau_loc_Data + "JetHT_Run2018D_26September26_2035_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	
    #Make full arrays of single Muon data
	SingleMu_2018A_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "SingleMu_Run2018A_15January26_0751_skim_Jan26Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	SingleMu_2018B_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "SingleMu_Run2018B_15January26_0731_skim_Jan26Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	SingleMu_2018C_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "SingleMu_Run2018C_15January26_0740_skim_Jan26Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	SingleMu_2018D_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "SingleMu_Run2018D_15January26_0815_skim_Jan26Skim/singleFileSkimForSubmission-NANO_NANO_*.root") 	
	JetHT_2018A_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "JetHT_Run2018A_13January26_1203_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	JetHT_2018B_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "JetHT_Run2018B_13January26_1228_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	JetHT_2018C_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "JetHT_Run2018C_13January26_1240_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root") 
	JetHT_2018D_DBT = glob.glob(Skimmed_4tau_loc_Data_DBT + "JetHT_Run2018D_13January26_1130_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root") 


	#Single MuonA debugging production
	SingleMu_2018A_Debug = glob.glob("/hdfs/store/user/twnelson/HH4Tau_EtAl/SkimDebugging/SingleMu_Run2018A_24March26_0456_skim_4TauFixed_NonEmpty/singleFileSkimForSubmission-NANO_NANO_*.root")
	#SingleMu_2018A_Debug = np.random.choice(SingleMu_2018A_Debug, 10)

	#print(SingleMu_2018A_Debug)


	#Offline debugging to test code for bugs
	SingleMu_2018A_Offline_SingleFile = glob.glob(Skimmed_4tau_loc_Data + "SingleMu_Run2018A_15January26_0751_skim_Jan26Skim/singleFileSkimForSubmission-NANO_NANO_12.root")
	ZZ4L_2018_Offline_SingleFile = glob.glob(Skimmed_4tau_loc_MC + "ZZTo4L_26August25_0757_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_12.root")

	#Make full arrays of backgrounds (DBT Skimmed)
	TTToSemiLeptonic_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "TTToSemiLeptonic_35August25_0448_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TTTo2L2Nu_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "TTTo2L2Nu_26August25_0719_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TTToHadronic_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "TTToHadronic_25October25_0813_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZ4L_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ZZTo4L_26August25_0757_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo2L2Nu_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ZZTo2L2Nu_04March26_0503_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo2L2Q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ZZTo2Q2L_26August25_1034_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo2Nu2Q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ZZTo2Nu2Q_04March26_0510_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo4Q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ZZTo4Q_04March26_0505_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	VV2l2nu_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WWTo2L2Nu_26August25_1040_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	#WWTo1L1Nu2Q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WWTo2L2Nu_26August25_1040_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WWTo4Q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WWTo4Q_04March26_0512_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ1l3nu_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WZTo1L3Nu_4f_26August25_1016_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZ2l2q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ZZTo2Q2L_26August25_1034_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ2l2q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WZTo2L2Q_26August25_0926_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ1l1nu2q_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WZTo1L1Nu2Q_26August25_0840_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT70to100_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-4to50_HT-70to100_12December25_1606_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT100to200_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-4to50_HT-100to200_12December25_1604_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT200to400_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-4to50_HT-200to400_12December25_1544_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT400to600_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-4to50_HT-400to600_12December25_1552_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT600toInf_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-4to50_HT-600toInf_12December25_1608_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT70to100_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-70to100_12December25_1556_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT100to200_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-100to200_12December25_1548_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT200to400_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-200to400_12December25_1559_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT400to600_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-400to600_12December25_1546_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT600to800_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-600to800_12December25_1555_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT800to1200_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-800to1200_12December25_1602_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT1200to2500_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-1200to2500_12December25_1547_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT2500toInf_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "DYJetsToLL_M-50_HT-2500toInf_12December25_1554_skim_Oldskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Ttchan_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ST_t-channel_top_4f_InclusiveDecays_26August25_0843_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Tbartchan_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ST_t-channel_antitop_4f_InclusiveDecays_26August25_0821_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TtW_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ST_tW_top_5f_inclusiveDecays_26August25_0753_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TbartW_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ST_tW_antitop_5f_inclusiveDecays_26August25_1030_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ST_schannel_4f_hadronicDecays_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ST_s-channel_4f_hadronicDecays_04March26_0506_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ST_schannel_4f_leptonDecays_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "ST_s-channel_4f_leptonDecays_04March26_0507_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT70To100_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-70To100_04March26_0515_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT100To200_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-100To200_26August25_0810_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT200To400_2018_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-200To400_26August25_0709_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT400To600_2018_DBT = np.append(glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-400To600_26August25_1014_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-400To600_OtherPart_26August25_1032_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT600To800_2018_DBT = np.append(glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-600To800_26August25_0755_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-600To800_OtherPart_26August25_0752_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT800To1200_2018_DBT = np.append(glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-800To1200_26August25_0708_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-800To1200_OtherPart_26August25_0925_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT1200To2500_2018_DBT = np.append(glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-120)0To2500_26August25_1016_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-1200To2500_OtherPart_26August25_1041_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT2500ToInf_2018_DBT = np.append(glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-2500ToInf_26August25_1047_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC_DBT + "WJetsToLNu_HT-2500ToInf_OtherPart_26August25_1043_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	QCD_HT50To100_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT50to100_23April26_0525_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT100To200_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT100to200_23April26_0519_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT200To300_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT200to300_23April26_0542_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT300To500_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT300to500_23April26_0555_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT500To700_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT500to700_23April26_0512_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT700To1000_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT700to1000_23April26_0528_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT1000To1500_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT1000to1500_23April26_0536_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT1500To2000_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT1500to2000_23April26_0539_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT2000ToInf_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "QCD_HT2000toInf_23April26_0541_skim_FourTauSkim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4Tau_2TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "2TeVSignal_4Tau_15October26_1136_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4Tau_2p5TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "2p5TeVSignal_4Tau_11November26_1006_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4Tau_3TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "3TeVSignal_4Tau_08October26_1056_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4Tau_1TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "1TeVSignal_4Tau_09October26_1549_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4Tau_1p5TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "1p5TeVSignal_4Tau_11November26_1007_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	
	Signal_HH_2V2Tau_2TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "2TeVSignal_2V2Tau_08November26_1518_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_2V2Tau_3TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "3TeVSignal_2V2Tau_08November26_1514_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_2V2Tau_1TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "1TeVSignal_2V2Tau_08November26_1510_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	
	Signal_HH_4V_2TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "2TeVSignal_4V_08November26_1521_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4V_3TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "3TeVSignal_4V_08November26_1528_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_4V_1TeV_DBT = glob.glob(Skimmed_4tau_loc_MC_DBT + "1TeVSignal_4V_08November26_1525_skim_DBT_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	
    #Make full arrays of backgrounds
	TTToSemiLeptonic_2018 = glob.glob(Skimmed_4tau_loc_MC + "TTToSemiLeptonic_25September26_2027_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TTTo2L2Nu_2018 = glob.glob(Skimmed_4tau_loc_MC + "TTTo2L2Nu_25September26_1821_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TTToHadronic_2018 = glob.glob(Skimmed_4tau_loc_MC + "TTToHadronic_25September26_1719_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZ4L_2018 = glob.glob(Skimmed_4tau_loc_MC + "ZZTo4L_25September26_1919_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo2L2Nu_2018 = glob.glob(Skimmed_4tau_loc_MC + "ZZTo2L2Nu_25September26_1908_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo2Nu2Q_2018 = glob.glob(Skimmed_4tau_loc_MC + "ZZTo2Nu2Q_25September26_2115_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ZZTo4Q_2018 = glob.glob(Skimmed_4tau_loc_MC + "ZZTo4Q_25September26_2113_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	VV2l2nu_2018 = glob.glob(Skimmed_4tau_loc_MC + "WWTo2L2Nu_25September26_2132_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	#WWTo1L1Nu2Q_2018 = glob.glob(Skimmed_4tau_loc_MC + "/singleFileSkimForSubmission-NANO_NANO_*.root")
	WWTo4Q_2018 = glob.glob(Skimmed_4tau_loc_MC + "WWTo4Q_25September26_1928_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ1l3nu_2018 = glob.glob(Skimmed_4tau_loc_MC + "WZTo1L3Nu_4f_25September26_2058_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ3l1nu_2018 = glob.glob(Skimmed_4tau_loc_MC + "WZTo3L1Nu_4f_25September26_2114_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root") #New
	ZZ2l2q_2018 = glob.glob(Skimmed_4tau_loc_MC + "ZZTo2Q2L_25September26_2116_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ2l2q_2018 = glob.glob(Skimmed_4tau_loc_MC + "WZTo2L2Q_25September26_2148_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WZ1l1nu2q_2018 = glob.glob(Skimmed_4tau_loc_MC + "WZTo1L1Nu2Q_25September26_2002_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT70to100_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-4to50_HT-70to100_25September26_2025_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT100to200_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-4to50_HT-100to200_25September26_1855_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT200to400_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-4to50_HT-200to400_25September26_2140_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT400to600_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-4to50_HT-400to600_25September26_1857_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M4to50_HT600toInf_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-4to50_HT-600toInf_25September26_1931_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT70to100_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-70to100_25September26_1901_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT100to200_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-100to200_25September26_2119_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT200to400_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-200to400_25September26_2122_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT400to600_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-400to600_25September26_2001_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT600to800_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-600to800_25September26_2104_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT800to1200_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-800to1200_25September26_2024_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT1200to2500_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-1200to2500_25September26_1817_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	DYJetsToLL_M50_HT2500toInf_2018 = glob.glob(Skimmed_4tau_loc_MC + "DYJetsToLL_M-50_HT-2500toInf_25September26_2143_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Ttchan_2018 = glob.glob(Skimmed_4tau_loc_MC + "ST_t-channel_top_4f_InclusiveDecays_25September26_2003_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Tbartchan_2018 = glob.glob(Skimmed_4tau_loc_MC + "ST_t-channel_antitop_4f_InclusiveDecays_25September26_1950_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TtW_2018 = glob.glob(Skimmed_4tau_loc_MC + "ST_tW_top_5f_inclusiveDecays_25September26_1911_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	TbartW_2018 = glob.glob(Skimmed_4tau_loc_MC + "ST_tW_antitop_5f_inclusiveDecays_25September26_1933_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ST_schannel_4f_hadronicDecays_2018 = glob.glob(Skimmed_4tau_loc_MC + "ST_s-channel_4f_hadronicDecays_25September26_2142_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	ST_schannel_4f_leptonDecays_2018 = glob.glob(Skimmed_4tau_loc_MC + "ST_s-channel_4f_leptonDecays_25September26_1905_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT70To100_2018 = glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-70To100_25September26_2151_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT100To200_2018 = glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-100To200_25September26_1941_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT200To400_2018 = glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-200To400_25September26_1912_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	WJetsToLNu_HT400To600_2018 = np.append(glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-400To600_25September26_2057_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-400To600_OtherPart_25September26_2114_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT600To800_2018 = np.append(glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-600To800_25September26_1819_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-600To800_OtherPart_25September26_1910_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT800To1200_2018 = np.append(glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-800To1200_25September26_1926_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-800To1200_OtherPart_25September26_2105_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT1200To2500_2018 = np.append(glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-1200To2500_25September26_2103_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-1200To2500_OtherPart_25September26_2056_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	WJetsToLNu_HT2500ToInf_2018 = np.append(glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-2500ToInf_25September26_2145_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"),
		glob.glob(Skimmed_4tau_loc_MC + "WJetsToLNu_HT-2500ToInf_OtherPart_25September26_2143_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root"))
	QCD_HT50To100 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT50to100_25September26_1948_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT100To200 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT100to200_25September26_2106_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT200To300 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT200to300_25September26_2133_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT300To500 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT300to500_25September26_2125_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT500To700 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT500to700_25September26_1934_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT700To1000 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT700to1000_25September26_2058_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT1000To1500 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT1000to1500_25September26_2111_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT1500To2000 = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT1500to2000_25September26_2147_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	QCD_HT2000ToInf = glob.glob(Skimmed_4tau_loc_MC + "QCD_HT2000toInf_25September26_2146_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_2TeV = glob.glob(Skimmed_4tau_loc_MC + "2TeVSignal_4Tau_15October26_1657_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_3TeV = glob.glob(Skimmed_4tau_loc_MC + "3TeVSignal_4Tau_07October26_1816_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_1TeV = glob.glob(Skimmed_4tau_loc_MC + "1TeVSignal_4Tau_09October26_1605_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")

	#Arrays of Signal
	#Signal_Base = "/hdfs/store/user/abdollah/RadionHH4tau_UL_Nov2025/"
	#HH_4Tau_2018_Signal = glob.glob()


	#Debugging MC
	SingleMu_2018A_Debug = SingleMu_2018A_Debug[:15] 
	JetHT_2018A_Debug = JetHT_2018A[:15]
	DYJets_Debug = DYJetsToLL_M50_HT1200to2500_2018[:15]

	file_dict_data_mc_mix = {
		"Data_Mu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in SingleMu_2018A_Debug],
		"Data_HT": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in JetHT_2018A_Debug],
		#"DYJetsToLL_M-50_HT-1200to2500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJets_Debug],
        "TTToSemiLeptonic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToSemiLeptonic_2018[:15]],
        "Signal_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2TeV[:5]]
		#"Data_Mu": SingleMu_2018A_Debug,
		#"Data_HT": JetHT_2018A_Debug,
		#"DYJetsToLL_M-50_HT-1200to2500": DYJets_Debug,
	}
	
    #Arrays of MVA files
	skimmed_MVA_Loc = "/hdfs/store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/MC_MVA/"
	ZZ4l_MVA = glob.glob(skimmed_MVA_Loc + "ZZTo4L_10September26_1505_skim_MVASkimming_p7_FullyUpdated/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_2TeV_MVA = glob.glob(skimmed_MVA_Loc + "2TeVSignal_4Tau_10September26_1514_skim_MVASkimming_p7_FullyUpdated/singleFileSkimForSubmission-NANO_NANO_*.root")
	Signal_HH_3TeV_MVA = glob.glob(Skimmed_4tau_loc_MC + "3TeVSignal_4Tau_07October26_1816_skim_MVA_Skim/singleFileSkimForSubmission-NANO_NANO_*.root")
#	TTToSemiLeptonic_MVA = glob.glob(skimmed_MVA_Loc + "/singleFileSkimForSubmission-NANO_NANO_*.root")
#	TTTo2L2Nu_MVA = glob.glob(skimmed_MVA_Loc + "/singleFileSkimForSubmission-NANO_NANO_*.root")
#	TTToHadronic_MVA = glob.glob(skimmed_MVA_Loc + "/singleFileSkimForSubmission-NANO_NANO_*.root")


	file_dict_MVA = {
		#"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4l_MVA],
        #"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4l_MVA[:25]],
        #"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/MC_MVA/ZZTo4L_10September26_1505_skim_MVASkimming_p7_FullyUpdated/singleFileSkimForSubmission-NANO_NANO_10.root"],
		"Signal_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2TeV]
		#"Signal_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_3TeV_MVA]
	}
	
	file_dict_DBT = {
		#"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4L_2018_DBT],
    #   "TTToSemiLeptonic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToSemiLeptonic_2018[:500]],
	#	"TTToHadronic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToHadronic_2018_DBT[:500]],
	#	"TTTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTTo2L2Nu_2018_DBT[:500]],
		"Signal_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_2TeV_DBT]
		#"Signal_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_3TeV_DBT]
	}

	file_dict_data_test = {
		#"Data_Mu" : [Skimmed_4tau_base_Data + "SingleMu_Run2018A_15January26_0751_skim_Jan26Skim/SingleMu_Run2018A.root"]
		#"Data_Mu": [Skimmed_4tau_base_Data + "SingleMu_Run2018A_15January26_0751_skim_Jan26Skim/singleFileSkimForSubmission-NANO_NANO_*.root"]
		#"Data_Mu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in SingleMu_2018A_Debug],
		#"Data_Mu": [file for file in SingleMu_2018A_Debug] 
		"Data_HT": ["root://cmsxrootd.hep.wisc.edu//store/user/twnelson/HH4Tau_EtAl/Skimmed_Files/2018/Data/JetHT_Run2018D_13January26_1130_skim_Newskim/singleFileSkimForSubmission-NANO_NANO_865.root"]
		#"Data_Mu": ["root://cmsxrootd.hep.wisc.edu//store/user/twnelson/HH4Tau_EtAl/SkimDebugging/SingleMu_Run2018A_24March26_0937_skim_NullSkimming/singleFileSkimForSubmission-NANO_NANO_402.root"] #Run a single file offline
	}

	file_dict_full_DBT = {
			"TTToSemiLeptonic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToSemiLeptonic_2018_DBT],
			"TTTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTTo2L2Nu_2018_DBT],
			"TTToHadronic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToHadronic_2018_DBT],
			"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4L_2018_DBT],
			"ZZTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZTo2L2Nu_2018_DBT],
			"ZZTo2Nu2Q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZTo2Nu2Q_2018_DBT],
			"VV2l2nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in VV2l2nu_2018_DBT],
			"ZZTo4Q" : ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZTo4Q_2018_DBT],
			"WWTo4Q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WWTo4Q_2018_DBT],
			"WZ1l3nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WZ1l3nu_2018_DBT],
			"ZZ2l2q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ2l2q_2018_DBT],
			"WZ2l2q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WZ2l2q_2018_DBT],
			"WZ1l1nu2q" : ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WZ1l1nu2q_2018_DBT],
			"DYJetsToLL_M-4to50_HT-70to100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT70to100_2018_DBT],
			"DYJetsToLL_M-4to50_HT-100to200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT100to200_2018_DBT],
			"DYJetsToLL_M-4to50_HT-200to400": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT200to400_2018_DBT],
			"DYJetsToLL_M-4to50_HT-400to600": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT400to600_2018_DBT],
			"DYJetsToLL_M-4to50_HT-600toInf":["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT600toInf_2018_DBT],
			"DYJetsToLL_M-50_HT-70to100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT70to100_2018_DBT],
			"DYJetsToLL_M-50_HT-100to200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT100to200_2018_DBT],
			"DYJetsToLL_M-50_HT-200to400": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT200to400_2018_DBT],
			"DYJetsToLL_M-50_HT-400to600": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT400to600_2018_DBT],
			"DYJetsToLL_M-50_HT-600to800": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT600to800_2018_DBT],
			"DYJetsToLL_M-50_HT-800to1200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT800to1200_2018_DBT],
			"DYJetsToLL_M-50_HT-1200to2500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT1200to2500_2018_DBT],
			"DYJetsToLL_M-50_HT-2500toInf": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT2500toInf_2018_DBT],
			"T-tchan": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Ttchan_2018_DBT],
			"Tbar-tchan": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Tbartchan_2018_DBT],
			"T-tW": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TtW_2018_DBT],
			"Tbar-tW": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TbartW_2018_DBT],
			"ST_s-channel_4f_hadronicDecays": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ST_schannel_4f_hadronicDecays_2018_DBT],
			"ST_s-channel_4f_leptonDecays": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ST_schannel_4f_leptonDecays_2018_DBT],
			"WJetsToLNu_HT-70To100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT70To100_2018_DBT],
			"WJetsToLNu_HT-100To200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT100To200_2018_DBT],
			"WJetsToLNu_HT-200To400": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT200To400_2018_DBT],
			"WJetsToLNu_HT-400To600": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT400To600_2018_DBT],
			"WJetsToLNu_HT-600To800": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT600To800_2018_DBT],
			"WJetsToLNu_HT-800To1200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT800To1200_2018_DBT],
			"WJetsToLNu_HT-1200To2500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT1200To2500_2018_DBT],
			"WJetsToLNu_HT-2500ToInf": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT2500ToInf_2018_DBT],
			"QCD_HT50to100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT50To100_DBT],
			"QCD_HT100to200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT100To200_DBT],
			"QCD_HT200to300": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT200To300_DBT],
			"QCD_HT300to500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT300To500_DBT],
			"QCD_HT500to700": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT500To700_DBT],
			"QCD_HT700to1000": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT700To1000_DBT],
			"QCD_HT1000to1500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT1000To1500_DBT],
			"QCD_HT1500to2000": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT1500To2000_DBT],
			"QCD_HT2000toInf": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT2000ToInf_DBT],
			"Data_Mu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in np.append(SingleMu_2018A_DBT, np.append(SingleMu_2018B_DBT, np.append(SingleMu_2018C_DBT,SingleMu_2018D_DBT)))],
			"Data_HT": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in np.append(JetHT_2018A_DBT, np.append(JetHT_2018B_DBT, np.append(JetHT_2018C_DBT,JetHT_2018D_DBT)))],
			"Signal_4Tau_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_2TeV_DBT],
			"Signal_4Tau_2p5TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_2p5TeV_DBT],
			"Signal_4Tau_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_3TeV_DBT],
			"Signal_4Tau_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_1TeV_DBT],
			"Signal_4Tau_1p5TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_1p5TeV_DBT],
			"Signal_2V2Tau_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2V2Tau_2TeV_DBT],
			"Signal_2V2Tau_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2V2Tau_3TeV_DBT],
			"Signal_2V2Tau_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2V2Tau_1TeV_DBT],
			"Signal_4V_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4V_2TeV_DBT],
			"Signal_4V_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4V_3TeV_DBT],
			"Signal_4V_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4V_1TeV_DBT],
		}
	
	ZZ_TTBar_Integer_Dict = {
			"Signal_4Tau_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_2TeV_DBT],
			"Signal_4Tau_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_3TeV_DBT],
			"Signal_4Tau_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_1TeV_DBT],
			"TTToSemiLeptonic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToSemiLeptonic_2018_DBT],
			"TTTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTTo2L2Nu_2018_DBT],
			"TTToHadronic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToHadronic_2018_DBT],
			"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4L_2018_DBT]
		}

	Oops_All_Signal = {
			#"Signal_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2TeV_DBT[:5]],
			#"Signal_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_3TeV_DBT[:5]],
			#"Signal_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_1TeV_DBT[:5]]
			"Signal_4Tau_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_2TeV_DBT[:10]],
			"Signal_4Tau_2p5TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_2p5TeV_DBT[:10]],
			"Signal_4Tau_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_3TeV_DBT[:10]],
			"Signal_4Tau_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_1TeV_DBT[:10]],
			"Signal_4Tau_1p5TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4Tau_1p5TeV_DBT[:10]],
			"TTToSemiLeptonic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToSemiLeptonic_2018_DBT[:10]],
			"TTTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTTo2L2Nu_2018_DBT[:10]],
			"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4L_2018_DBT[:10]],
		#	"Signal_2V2Tau_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2V2Tau_2TeV_DBT[:5]],
		#	"Signal_2V2Tau_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2V2Tau_3TeV_DBT[:5]],
		#	"Signal_2V2Tau_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2V2Tau_1TeV_DBT[:5]],
		#	"Signal_4V_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4V_2TeV_DBT[:5]],
		#	"Signal_4V_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4V_3TeV_DBT[:5]],
		#	"Signal_4V_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_4V_1TeV_DBT[:5]],
		}

	file_dict_full_MVA = {
			"TTToSemiLeptonic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToSemiLeptonic_2018],
			"TTTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTTo2L2Nu_2018],
			"TTToHadronic": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TTToHadronic_2018],
			"ZZ4l": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ4L_2018],
			"ZZTo2L2Nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZTo2L2Nu_2018],
			"ZZTo2Nu2Q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZTo2Nu2Q_2018],
			"VV2l2nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in VV2l2nu_2018],
			"ZZTo4Q" : ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZTo4Q_2018],
			"WWTo4Q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WWTo4Q_2018],
			"WZ1l3nu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WZ1l3nu_2018],
			"ZZ2l2q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ZZ2l2q_2018],
			"WZ2l2q": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WZ2l2q_2018],
			"WZ1l1nu2q" : ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WZ1l1nu2q_2018],
			"DYJetsToLL_M-4to50_HT-70to100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT70to100_2018],
			"DYJetsToLL_M-4to50_HT-100to200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT100to200_2018],
			"DYJetsToLL_M-4to50_HT-200to400": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT200to400_2018],
			"DYJetsToLL_M-4to50_HT-400to600": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT400to600_2018],
			"DYJetsToLL_M-4to50_HT-600toInf":["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M4to50_HT600toInf_2018],
			"DYJetsToLL_M-50_HT-70to100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT70to100_2018],
			"DYJetsToLL_M-50_HT-100to200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT100to200_2018],
			"DYJetsToLL_M-50_HT-200to400": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT200to400_2018],
			"DYJetsToLL_M-50_HT-400to600": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT400to600_2018],
			"DYJetsToLL_M-50_HT-600to800": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT600to800_2018],
			"DYJetsToLL_M-50_HT-800to1200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT800to1200_2018],
			"DYJetsToLL_M-50_HT-1200to2500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT1200to2500_2018],
			"DYJetsToLL_M-50_HT-2500toInf": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in DYJetsToLL_M50_HT2500toInf_2018],
			"T-tchan": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Ttchan_2018],
			"Tbar-tchan": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Tbartchan_2018],
			"T-tW": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TtW_2018],
			"Tbar-tW": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in TbartW_2018],
			"ST_s-channel_4f_hadronicDecays": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ST_schannel_4f_hadronicDecays_2018],
			"ST_s-channel_4f_leptonDecays": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in ST_schannel_4f_leptonDecays_2018],
			"WJetsToLNu_HT-70To100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT70To100_2018],
			"WJetsToLNu_HT-100To200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT100To200_2018],
			"WJetsToLNu_HT-200To400": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT200To400_2018],
			"WJetsToLNu_HT-400To600": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT400To600_2018],
			"WJetsToLNu_HT-600To800": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT600To800_2018],
			"WJetsToLNu_HT-800To1200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT800To1200_2018],
			"WJetsToLNu_HT-1200To2500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT1200To2500_2018],
			"WJetsToLNu_HT-2500ToInf": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in WJetsToLNu_HT2500ToInf_2018],
			"QCD_HT50to100": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT50To100],
			"QCD_HT100to200": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT100To200],
			"QCD_HT200to300": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT200To300],
			"QCD_HT300to500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT300To500],
			"QCD_HT500to700": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT500To700],
			"QCD_HT700to1000": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT700To1000],
			"QCD_HT1000to1500": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT1000To1500],
			"QCD_HT1500to2000": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT1500To2000],
			"QCD_HT2000toInf": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in QCD_HT2000ToInf],
			"Data_Mu": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in np.append(SingleMu_2018A, np.append(SingleMu_2018B, np.append(SingleMu_2018C,SingleMu_2018D)))],
			"Data_HT": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in np.append(JetHT_2018A, np.append(JetHT_2018B, np.append(JetHT_2018C,JetHT_2018D)))],
			"Signal_2TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_2TeV],
			"Signal_3TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_3TeV],
			"Signal_1TeV": ["root://cmsxrootd.hep.wisc.edu//" + file[6:] for file in Signal_HH_1TeV]
		}
	
	
	#Set file dictionary and list of backgrounds prior to running processor
	#file_dict = file_dict_data_test
	
	#file_dict = file_dict_full_MVA
	file_dict = file_dict_full_DBT
	
	#file_dict = file_dict_MVA
	#file_dict = file_dict_DBT
	#file_dict = file_dict_prob
	
	#file_dict = file_dict_test
	#file_dict = file_dict_data_mc_mix


	#Pull in the weight and event count prior to skimming information
	#with open("genWeightSum_JSON.json") as json_file:
	#with open("genWeightSum_2018_WithQCD_JSON.json") as json_file:
	with open("genWeightSum_2018_UpdatedAllSignal_JSON.json") as json_file:
		sumWEvents_Dict = json.load(json_file)

#	with open("numEvents_JSON.json") as json_file:
#		numEvents_Dict = json.load(json_file)
	
	trigger_bit_dict = {0:"NoTrigger",1:"SingleMuonTrigger",2:"HTMETMHTTrigger",3:"BothTriggers"}
	#WP_Array = np.linspace(start=0.85,stop=0.95,num=11) 
	#WP_Array = [0.92]
	#WP_Array = [0.0, 0.932]
	#WP_Array = [0.932]
	WP_Array = [0.85]
	#WP_Array = [0.0,0.85,0.86,0.87,0.89,0.88,0.90,0.91,0.92,0.93,0.94,0.95,0.96]
	#WP_Array = [0.931,0.932,0.933,0.934,0.935,0.936,0.937,0.938,0.939]
	trigger_bit = 3

	for n_taus in range(4,5):
		#for trigger_bit in range(3,4):
		for wp in WP_Array:
			print("About to run processor")
			#Set up parquet directory
			dir_name = "ParquetFiles_" + str(time.gmtime()[0]) + "_" + str(time.gmtime()[1]) + "_" + str(time.gmtime()[2]) + "_" + str(time.gmtime()[3]) + str(time.gmtime()[4]) + "_SignalScaledto1pb"
			try:
			    os.mkdir("/hdfs/store/user/twnelson/HH4Tau_EtAl/Parquet_Files/2018/" + dir_name)
			except FileExistError:
				print("Directory already exists")

			#Output directory for coffea file(s)
			coffea_out_dir = "Output_" + in_year + "MCData"
			try:
				os.mkdir(coffea_out_dir)
			except FileExistError:
				print("Directory Already Exists")
			
			start_time = time.time()
			if (run_on_condor):
				print(f"https://{socket.gethostname()}:8009/user/{os.environ['USER']}/{cluster.dashboard_link}")
		#	if (wp == 0.0):
		#		fourtau_out = runner(file_dict_full_MVA, treename="Events", processor_instance=AnalysisProcessor.Analysis4TauProcessor(sumWEvents_Dict = sumWEvents_Dict, nBoostedTaus = n_taus, Trigger_Code = trigger_bit, Tau_WP = wp, use_DBT = False, parquet_loc = dir_name)) #Modified for NanoAOD (changd treename)
			if (wp != 0.0):
				fourtau_out = runner(file_dict_full_DBT, treename="Events", processor_instance=AnalysisProcessor.Analysis4TauProcessor(sumWEvents_Dict = sumWEvents_Dict, nBoostedTaus = n_taus, Trigger_Code = trigger_bit, Tau_WP = wp, use_DBT = True, parquet_loc = dir_name, year = in_year)) #Modified for NanoAOD (changd treename)
				#fourtau_out = runner(Oops_All_Signal, treename="Events", processor_instance=AnalysisProcessor.Analysis4TauProcessor(sumWEvents_Dict = sumWEvents_Dict, nBoostedTaus = n_taus, Trigger_Code = trigger_bit, Tau_WP = wp, use_DBT = True, parquet_loc = dir_name)) #Modified for NanoAOD (changd treename)
				#fourtau_out = runner(ZZ_TTBar_Integer_Dict, treename="Events", processor_instance=AnalysisProcessor.Analysis4TauProcessor(sumWEvents_Dict = sumWEvents_Dict, nBoostedTaus = n_taus, Trigger_Code = trigger_bit, Tau_WP = wp, use_DBT = True, parquet_loc = dir_name)) #Modified for NanoAOD (changd treename)
				#fourtau_out = runner(Oops_All_Signal, treename="Events", processor_instance=AnalysisProcessor.Analysis4TauProcessor(sumWEvents_Dict = sumWEvents_Dict, nBoostedTaus = n_taus, Trigger_Code = trigger_bit, Tau_WP = wp, use_DBT = True, parquet_loc = dir_name)) #Modified for NanoAOD (changd treename)
			end_time = time.time()
			time_running = end_time-start_time
			print("It takes about %.1f s to run the coffea processor with %d boosted tau selections"%(time_running,n_taus))
			
			#Save coffea file
			#out_file = "Null_Null.coffea"
			if (wp == 0.0):
				outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_4TauSamples_MVAWP_p" + str(wp)[2:] + "_FullDataMC_AllSignal_LoosePt_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026_Dup.coffea")
				#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_4TauSamples_MVAWP_p" + str(wp)[2:] + "_Signal_WithChargeHist_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026.coffea")
			if (wp != 0.0):
				outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_AllFinalState_DBTWP_p" + str(wp)[2:] + "_FullDataMC_AllSignal_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026_SignalScaledto1pb.coffea")
				#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_AllFinalState_DBTWP_p" + str(wp)[2:] + "_FullDataMC_AllSignal_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026_LoosenedDBTScore.coffea")
				#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_AllFinalState_DBTWP_p" + str(wp)[2:] + "_ZZTTBar_IntegerSignalOnly_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026_FurtherLoosenedDBTScore.coffea")
				#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"TestTestTest.coffea") 
				#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_4TauSamples_DBTWP_p" + str(wp)[2:] + "_OopsAllSignal_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026.coffea")
				#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_4TauSamples_DBTWP_p" + str(wp)[2:] + "_Signal_WithChargeHist_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026.coffea")
			
            #outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_4TauSamples_MVAWP_p" + str(wp)[2:] + "_Signal_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026.coffea")
			#outfile = os.path.join(os.getcwd() + "/Output_2018MCData/", f"output_{n_taus}_boosted_tau_selec_4TauSamples_DBTWP_p" + str(wp)[2:] + "_Signal_" + trigger_bit_dict[trigger_bit]	+ "_Coffea2026.coffea")
			
			util.save(fourtau_out, outfile)
			print(f"Saved output to {outfile}")	
