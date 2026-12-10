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

class GenProcessor(processor.ProcessorABC):
	def __init__(self):
		pass

	def process(self, events):
		try:
			dataset = events.metadata['dataset']
			boostedtau = ak.zip( 
				{
					"pt": events.boostedTau.pt,
					"mass": events.boostedTau.mass,
					"eta": events.boostedTau.eta,
					"phi": events.boostedTau.phi,
					"charge": events.boostedTau.charge,
					"iso": events.boostedTau.idDeepTau2018v2p7VSjet,
					"DBT": events.boostedTau.rawDeepTau2018v2p7VSjet,
                    "DBT_bit": events.boostedTau.idDeepTau2018v2p7VSjet,
					"decay": events.boostedTau.idDecayModeOldDMs,
				},
				with_name="BoostedTauArray",
				behavior=candidate.behavior,
			)

			GenRadion = events.GenPart[(events.GenPart.pdgId == 35)]
			GenHiggs = events.GenPart[(events.GenPart.pdgId == 25)]
			GenTau = events.GenPart[(np.abs(events.GenPart.pdgId) == 15)]
			
			#############
			#Set Up Histograms
			#############	

			#Control Regions Axis
			region_array = ["All"] 
		#	binning_array = [990,995,997,998,999,1000,1001,1002,1003,1005,1100,1490,1495,1497,1498,1499,1500,1501,1502,1503,1505,1510,1990,1995,1997,1998,1999,
		#			2000,2001,2002,2003,2005,2010,2490,2495,2497,2498,2499,2500,2501,2502,2503,2505,2510,2990,2995,2997,2998,2999,3000,3001,3002,3003,3005,3010]
			binning_array = [990,995,997,998,999,1000,1001,1002,1003,1005,1100,1490,1495,1497,1498,1499,1500,1501,1502,1503,1505,1510,1990,1995,1997,1998,1999,
					2000,2001,2002,2003,2005,2010,2490,2495,2497,2498,2499,2500,2501,2502,2503,2505,2510,2990,2995,2997,2998,2999,3000,3001,3002,3003,3005,3010]


			
			#Gen Histograms 
			h_Gen_X_Mass = hist.Hist.new.Regular(100,800,3400, label = r"Gen X Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_Gen_DiHiggs_Mass = hist.Hist.new.Regular(100,800,3400, label = r"Gen Di-Higgs Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
			h_Gen_FourTau_Mass = hist.Hist.new.Regular(100,800,3400, label = r"Gen 4$\tau$ Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
		#	h_Gen_X_Mass = hist.Hist.new.Var(binning_array, label = r"Gen X Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
		#	h_Gen_DiHiggs_Mass = hist.Hist.new.Var(binning_array, label = r"Gen Di-Higgs Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()
		#	h_Gen_FourTau_Mass = hist.Hist.new.Var(binning_array, label = r"Gen 4$\tau$ Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()

			#Reco Histgograms
			h_Reco_Mass = hist.Hist.new.Regular(100,0,4000, label = r"Gen 4$\tau$ Mass (GeV)", overflow = False).StrCat(region_array, growth=False, name = "region").Weight()

			#Obtain Gen Histograms
			h_Gen_X_Mass.fill(ak.ravel(GenRadion[GenRadion.status == 22].mass),region = "All")
			#Gen Di-Higgs
			GenHiggs = GenHiggs[GenHiggs.parent.pdgId == 35]
			Num_Odd_Higgs_Events = ak.sum(ak.num(GenHiggs,axis=1) > 2)

			GenHiggs = GenHiggs[ak.argsort(GenHiggs.pt, axis=1, ascending = False)] #Sort Higgs by descending pT
			GenHiggs1_FourVec = ak.zip({"pt":GenHiggs[:,0].pt , "phi":GenHiggs[:,0].phi , "eta":GenHiggs[:,0].eta , "M": GenHiggs[:,0].mass},with_name="Momentum4D")
			GenHiggs1_FourVec.to_pxpypzenergy()
			GenHiggs2_FourVec = ak.zip({"pt":GenHiggs[:,1].pt , "phi":GenHiggs[:,1].phi , "eta":GenHiggs[:,1].eta , "M": GenHiggs[:,1].mass},with_name="Momentum4D")
			GenHiggs2_FourVec.to_pxpypzenergy()

			h_Gen_DiHiggs_Mass.fill(ak.ravel((GenHiggs1_FourVec + GenHiggs2_FourVec).M),region = "All")

			#Gen Four Tau
			GenTau = GenTau[(GenTau.parent.pdgId == 25)]
			GenTau = ak.drop_none(GenTau,axis=1) #Drop the Nones that show up mysteriously
			Num_Odd_Tau_Events = ak.sum(ak.num(GenTau,axis=1) > 4)
			GenTau[ak.argsort(GenTau.pt, axis=1, ascending = False)] #Force gen Taus to be sorted by descending pT
			GenTau1_FourVec = ak.zip({"pt":GenTau[:,0].pt , "phi":GenTau[:,0].phi , "eta":GenTau[:,0].eta , "M": GenTau[:,0].mass},with_name="Momentum4D")
			GenTau1_FourVec.to_pxpypzenergy()
			GenTau_SansLead = GenTau[:,1:]
			LeadTau_Pair = GenTau_SansLead[GenTau_SansLead.genPartIdxMother == GenTau[:,0].genPartIdxMother]
			GenTau2_FourVec = ak.zip({"pt":LeadTau_Pair[:,0].pt , "phi":LeadTau_Pair[:,0].phi , "eta":LeadTau_Pair[:,0].eta , "M": LeadTau_Pair[:,0].mass},with_name="Momentum4D")
			GenTau2_FourVec.to_pxpypzenergy()
			Tau_Rem = GenTau_SansLead[GenTau_SansLead.genPartIdxMother != GenTau[:,0].genPartIdxMother]
			GenTau3_FourVec = ak.zip({"pt":Tau_Rem[:,0].pt , "phi":Tau_Rem[:,0].phi , "eta":Tau_Rem[:,0].eta , "M": Tau_Rem[:,0].mass},with_name="Momentum4D")
			GenTau3_FourVec.to_pxpypzenergy()
			GenTau4_FourVec = ak.zip({"pt":Tau_Rem[:,1].pt , "phi":Tau_Rem[:,1].phi , "eta":Tau_Rem[:,1].eta , "M": Tau_Rem[:,1].mass},with_name="Momentum4D")
			GenTau4_FourVec.to_pxpypzenergy()

			h_Gen_FourTau_Mass.fill(ak.ravel((GenTau1_FourVec + GenTau2_FourVec + GenTau3_FourVec + GenTau4_FourVec).M), region = "All")

			#Find Reco taus matched to Gen Taus	

			return{
				dataset:{
					#Gen Distributions
					"h_Gen_X_Mass": h_Gen_X_Mass,
					"h_Gen_DiHiggs_Mass": h_Gen_DiHiggs_Mass,
					"h_Gen_4Tau_Mass": h_Gen_FourTau_Mass,
                    "N_Events": ak.num(GenRadion.status,axis=0),
					"N_Events_Raw": ak.num(boostedtau,axis=0),
					"N_OddGenHiggsEvents": Num_Odd_Higgs_Events,
					"N_OddGenTauEvents": Num_Odd_Tau_Events,
				}
			}

		
		except Exception as err:
			raise ValueError(f"Here is (hopefully) a more useful error message: {err}")

		def postprocess(self, accumlator):
			pass

