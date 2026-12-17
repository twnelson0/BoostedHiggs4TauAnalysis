import awkward as ak
import numpy as np

#Era Enumeration
class RunEra_Enum(Enum):
	MC_2018=0
	UL_2018_A=1
	UL_2018_B=2
	UL_2018_C=3
	UL_2018_D=4
	UL_2016APV=5
	UL_2016NonAPV=6
	UL_2016_B=7
	UL_2016_C=8
	UL_2016_D=9
	UL_2016_E=10
	UL_2016_F=11
	UL_2016_FLate=12
	UL_2016_G=13
	UL_2016_H=14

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

	#Correct nPV 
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
	if (year == "2016"):
		if (not(isData)):
			runera = RunEra_Enum["MC_2016"] #APV Non-APV split Needs to be handeled
		else:
			if (ak.all(run_num) >= 272007 and ak.all(run_num) <= 275376):
				runera = RunEra_Enum["UL_2016_B"]
			if (ak.all(run_num) >= 275657  and ak.all(run_num) <= 276283):
				runera = RunEra_Enum["UL_2016_C"]
			if (ak.all(run_num) >= 276315 and ak.all(run_num) <= 276811):
				runera = RunEra_Enum["UL_2016_D"]
			if (ak.all(run_num) >= 276831  and ak.all(run_num) <= 277420):
				runera = RunEra_Enum["UL_2016_E"]
			if ((ak.all(run_num) >= 277772 and ak.all(run_num) <= 278768) or ak.all(run_num) ==278770):
				runera = RunEra_Enum["UL_2016_F"]
			if ((ak.all(run_num) >= 278801 and ak.all(run_num) <= 278808) or ak.all(run_num) == 278769):
				runera = RunEra_Enum["UL_2016_FLate"]
			if (ak.all(run_num) >= 278820 and ak.all(run_num) <= 280385):
				runera = RunEra_Enum["UL_2016_G"]
			if (ak.all(run_num) >= 280919 and ak.all(run_num) <= 284044):
				runera = RunEra_Enum["UL_2016_H"]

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
	if (runera == RunEra_Enum["UL_2016_B"]):
		METX_Corr = -(-0.0214894*nPV +-0.188255)
		METY_Corr = -(0.0876624*nPV +0.812885)
	if (runera == RunEra_Enum["UL_2016_C"]):
		METX_Corr = -(-0.032209*nPV +0.067288)
		METY_Corr = -(0.113917*nPV +0.743906)
	if (runera == RunEra_Enum["UL_2016_D"]):
		METX_Corr = -(-0.0293663*nPV +0.21106)
		METY_Corr = -(0.11331*nPV +0.815787)
	if (runera == RunEra_Enum["UL_2016_E"]):
		METX_Corr = -(-0.0132046*nPV +0.20073)
		METY_Corr = -(0.134809*nPV +0.679068)
	if (runera == RunEra_Enum["UL_2016_F"]):
		METX_Corr = -(-0.0543566*nPV +0.816597)
		METY_Corr = -(0.114225*nPV +1.17266)
	if (runera == RunEra_Enum["UL_2016_FLate"]):
		METX_Corr = -(0.134616*nPV +-0.89965)
		METY_Corr = -(0.0397736*nPV +1.0385)
	if (runera == RunEra_Enum["UL_2016_G"]):
		METX_Corr = -(0.121809*nPV +-0.584893)
		METY_Corr = -(0.0558974*nPV +0.891234)
	if (runera == RunEra_Enum["UL_2016_H"]):
		METX_Corr = -(0.0868828*nPV +-0.703489)
		METY_Corr = -(0.0888774*nPV +0.902632)
	if (runera == RunEra_Enum["UL_2016NonAPV"]):
		METX_Corr = -(-0.153497*nPV +-0.231751)
		METY_Corr = -(0.00731978*nPV +0.243323)
	if (runera == RunEra_Enum["UL_2016APV"]):
		METX_Corr = -(-0.188743*nPV +0.136539)
		METY_Corr = -(0.0127927*nPV +0.117747)

	#Obtain corectected MET
	CorrectedMET_x = uncorrMET_pt*np.cos(uncorrMET_phi) + METX_Corr
	CorrectedMET_y = uncorrMET_pt*np.cos(uncorrMET_phi) + METX_Corr

	CorrectedMET = np.sqrt(CorrectedMET_x**2 + CorrectedMET_y**2)

	CorrectedPhi = vec_PhiCorrections(CorrectedMET_x,CorrectedMET_y)

	MET_Phi_Corr["MET_pt_corr"] = CorrectedMET
	MET_Phi_Corr["MET_phi_corr"] =	CorrectedPhi

	return MET_Phi_Corr

