//Maya ASCII 2023 scene
//Name: Bolt_12_B.ma
//Last modified: Sun, Feb 22, 2026 05:28:33 PM
//Codeset: 1251
requires maya "2023";
requires "stereoCamera" "10.0";
requires "mtoa" "5.1.0";
requires "COLLADA" "3.05B";
requires "TurtleForMaya2008" "4.1.0.5";
requires "MayaKrakatoa" "1.0";
requires "RNAMayaShader" "RNAShader 1.06.30 for Maya 2013.5 (Nov 16 2012, 13:11:04)";
requires "RenderMan_for_Maya" "3.0.2";
requires "dmm_cinematic" "1.2.0";
requires "TurtleForMaya2009" "5.0.0.3";
requires "boolPro_2012_Win32" "2011";
requires "mtor" "4.0";
requires "fTrax" "0.2.5";
requires "s3dMayaActorInfo" "1.0";
requires "granny" "2.8.49.0";
requires "maxwell" "2.7.4";
requires "hctMayaPhysics" "6.5.0.2 (6.5.0 RC1)";
requires "hkmayaphysics" "4.6.0.1 (4.6.0 Beta)";
requires "shaveNode" "1.1";
requires "hkmayasceneexport" "4.6.0.1 (4.6.0 Beta)";
requires "materialshader" "materialShader 4.4 for Maya 2011.0 (Jun  7 2011)";
requires "j3d_modoShader.py" "Unknown";
requires "liquid" " 1.8b38 for prman13/Maya7.0.1, 12. Dec. 2007 : 10:48 ";
requires "markers" "2011 - 64 bit";
requires "materialShader" "materialShader 4.4 for Maya 2011.0 (May 24 2012)";
requires "s3dMayaDecalSupport" "5.0";
requires "mtorsubdiv" "1.1";
requires "neo" "6.0";
requires "ngSkinTools" "1.0.960";
requires "prefab" "2011 - 64 bit";
requires "pyloPlugin.py" "1.0";
requires "redshift4maya" "2.5.46";
requires "rpmaya" "2.0";
requires "s3dMayaExport" "5.0";
requires "s3dMayaRefManager" "5.0";
requires "s3dMayaSceneExport" "5.0";
currentUnit -l centimeter -a degree -t ntsc;
fileInfo "application" "maya";
fileInfo "product" "Maya 2023";
fileInfo "version" "2023";
fileInfo "cutIdentifier" "202202161415-df43006fd3";
fileInfo "osv" "Windows 10 Pro v2009 (Build: 19045)";
fileInfo "UUID" "E5E8D0F2-45DB-8B81-1352-CA92E79F18F0";
createNode transform -n "Bolt_12_B";
	rename -uid "DCC22D0E-4396-9A75-2D43-A386C54A179D";
	addAttr -is true -ci true -k true -sn "currentUVSet" -ln "currentUVSet" -dt "string";
	setAttr ".rp" -type "double3" 0 0 -1.7347234759768071e-18 ;
	setAttr ".sp" -type "double3" 0 0 -1.7347234759768071e-18 ;
	setAttr -k on ".currentUVSet" -type "string" "map1";
createNode mesh -n "Bolt_12_BShape" -p "Bolt_12_B";
	rename -uid "3E7AD7B0-41C2-FFAE-380F-D88642D914EE";
	setAttr -k off ".v";
	setAttr ".vir" yes;
	setAttr ".vif" yes;
	setAttr ".uvst[0].uvsn" -type "string" "map1";
	setAttr ".cuvs" -type "string" "map1";
	setAttr ".dcc" -type "string" "Ambient+Diffuse";
	setAttr -s 1955 ".pt";
	setAttr ".pt[66]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[67]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[68]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[69]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[70]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[71]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[72]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[73]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[74]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[75]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[76]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[77]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[78]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[79]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[80]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[81]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[82]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[83]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[84]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[85]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[86]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[87]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[88]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[89]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[90]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[91]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[92]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[93]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[94]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[95]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[96]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[97]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[98]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[99]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[100]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[101]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[102]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[103]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[104]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[105]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[106]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[107]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[108]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[109]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[110]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[111]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[112]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[113]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[114]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[115]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[116]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[117]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[118]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[119]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[120]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[121]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[122]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[123]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[124]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[125]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[126]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[127]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[128]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[129]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[130]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[131]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[132]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[133]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[134]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[135]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[136]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[137]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[138]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[139]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[140]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[141]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[142]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[143]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[144]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[145]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[146]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[147]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[148]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[149]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[150]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[151]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[152]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[153]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[154]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[155]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[156]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[157]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[158]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[159]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[160]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[161]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[162]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[163]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[164]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[165]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[166]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[167]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[168]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[169]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[170]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[171]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[172]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[173]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[174]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[175]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[176]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[177]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[178]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[179]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[180]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[181]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[182]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[183]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[184]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[185]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[186]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[187]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[188]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[189]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[190]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[191]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[192]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[193]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[194]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[195]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[196]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[197]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[198]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[199]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[200]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[201]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[202]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[203]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[204]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[205]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[206]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[207]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[208]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[209]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[210]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[211]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[212]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[213]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[214]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[215]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[216]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[217]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[218]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[219]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[220]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[221]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[222]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[223]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[224]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[225]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[226]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[227]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[228]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[229]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[230]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[231]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[232]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[233]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[234]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[235]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[236]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[237]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[238]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[239]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[240]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[241]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[242]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[243]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[244]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[245]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[246]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[247]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[248]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[249]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[250]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[251]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[252]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[253]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[254]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[255]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[256]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[257]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[258]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[259]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[260]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[261]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[262]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[263]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[264]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[265]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[266]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[267]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[268]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[269]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[270]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[271]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[272]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[273]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[274]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[275]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[276]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[277]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[278]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[279]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[280]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[281]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[282]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[283]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[284]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[285]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[286]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[287]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[288]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[289]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[290]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[291]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[292]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[293]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[294]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[295]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[296]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[297]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[298]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[299]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[300]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[301]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[302]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[303]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[304]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[305]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[306]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[307]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[308]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[309]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[310]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[311]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[312]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[313]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[314]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[315]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[316]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[317]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[318]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[319]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[320]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[321]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[322]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[323]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[324]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[325]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[326]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[327]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[328]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[329]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[330]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[331]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[332]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[333]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[334]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[335]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[336]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[337]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[338]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[339]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[340]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[341]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[342]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[343]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[344]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[345]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[346]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[347]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[348]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[349]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[350]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[351]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[352]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[353]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[354]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[355]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[356]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[357]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[358]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[359]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[360]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[361]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[362]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[363]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[364]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[365]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[366]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[367]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[368]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[369]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[370]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[371]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[372]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[373]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[374]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[375]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[376]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[377]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[378]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[379]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[380]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[381]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[382]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[383]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[384]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[385]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[386]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[387]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[388]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[389]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[390]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[391]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[392]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[393]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[394]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[395]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[396]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[397]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[398]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[399]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[400]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[401]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[402]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[403]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[404]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[405]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[406]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[407]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[408]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[409]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[410]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[411]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[412]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[413]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[414]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[415]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[416]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[417]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[418]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[419]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[420]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[421]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[422]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[423]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[424]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[425]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[426]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[427]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[428]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[429]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[430]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[431]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[432]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[433]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[434]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[435]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[436]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[437]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[438]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[439]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[440]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[441]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[442]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[443]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[444]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[445]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[446]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[447]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[448]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[449]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[450]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[451]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[452]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[453]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[454]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[455]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[456]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[457]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[458]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[459]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[460]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[461]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[462]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[463]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[464]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[465]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[466]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[467]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[468]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[469]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[470]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[471]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[472]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[473]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[474]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[475]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[476]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[477]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[478]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[479]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[480]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[481]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[482]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[483]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[484]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[485]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[486]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[487]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[488]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[489]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[490]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[491]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[492]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[493]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[494]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[495]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[496]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[497]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[498]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[499]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[500]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[501]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[502]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[503]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[504]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[505]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[506]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[507]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[508]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[509]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[510]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[511]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[512]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[513]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[514]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[515]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[516]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[517]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[518]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[519]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[520]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[521]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[522]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[523]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[524]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[525]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[526]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[527]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[528]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[529]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[530]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[531]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[532]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[533]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[534]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[535]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[536]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[537]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[538]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[539]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[540]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[541]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[542]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[543]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[544]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[545]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[546]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[547]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[548]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[549]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[550]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[551]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[552]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[553]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[554]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[555]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[556]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[557]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[558]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[559]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[560]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[561]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[562]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[563]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[564]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[565]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[566]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[567]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[568]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[569]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[570]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[571]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[572]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[573]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[574]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[575]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[576]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[577]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[578]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[579]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[580]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[581]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[582]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[583]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[584]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[585]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[586]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[587]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[588]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[589]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[590]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[591]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[592]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[593]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[594]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[595]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[596]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[597]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[598]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[599]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[600]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[601]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[602]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[603]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[604]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[605]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[606]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[607]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[608]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[609]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[610]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[611]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[612]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[613]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[614]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[615]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[616]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[617]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[618]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[619]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[620]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[621]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[622]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[623]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[624]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[625]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[626]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[627]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[628]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[629]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[630]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[631]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[632]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[633]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[634]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[635]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[636]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[637]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[638]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[639]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[640]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[641]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[642]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[643]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[644]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[645]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[646]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[647]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[648]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[649]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[650]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[651]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[652]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[653]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[654]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[655]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[656]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[657]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[658]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[659]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[660]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[661]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[662]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[663]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[664]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[665]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[666]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[667]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[668]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[669]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[670]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[671]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[672]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[673]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[674]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[675]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[676]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[677]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[678]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[679]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[680]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[681]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[682]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[683]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[684]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[685]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[686]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[687]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[688]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[689]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[690]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[691]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[692]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[693]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[694]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[695]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[696]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[697]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[698]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[699]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[700]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[701]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[702]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[703]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[704]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[705]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[706]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[707]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[708]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[709]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[710]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[711]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[712]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[713]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[714]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[715]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[716]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[717]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[718]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[719]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[720]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[721]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[722]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[723]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[724]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[725]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[726]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[727]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[728]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[729]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[730]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[731]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[732]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[733]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[734]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[735]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[736]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[737]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[738]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[739]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[740]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[741]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[742]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[743]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[744]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[745]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[746]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[747]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[748]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[749]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[750]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[751]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[752]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[753]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[754]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[755]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[756]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[757]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[758]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[759]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[760]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[761]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[762]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[763]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[764]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[765]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[766]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[767]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[768]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[769]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[770]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[771]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[772]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[773]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[774]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[775]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[776]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[777]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[778]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[779]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[780]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[781]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[782]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[783]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[784]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[785]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[786]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[787]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[788]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[789]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[790]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[791]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[792]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[793]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[794]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[795]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[796]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[797]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[798]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[799]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[800]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[801]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[802]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[803]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[804]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[805]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[806]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[807]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[808]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[809]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[810]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[811]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[812]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[813]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[814]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[815]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[816]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[817]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[818]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[819]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[820]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[821]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[822]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[823]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[824]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[825]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[826]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[827]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[828]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[829]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[830]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[831]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[832]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[833]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[834]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[835]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[836]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[837]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[838]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[839]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[840]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[841]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[842]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[843]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[844]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[845]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[846]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[847]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[848]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[849]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[850]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[851]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[852]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[853]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[854]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[855]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[856]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[857]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[858]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[859]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[860]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[861]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[862]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[863]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[864]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[865]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[866]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[867]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[868]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[869]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[870]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[871]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[872]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[873]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[874]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[875]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[876]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[877]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[878]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[879]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[880]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[881]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[882]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[883]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[884]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[885]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[886]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[887]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[888]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[889]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[890]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[891]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[892]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[893]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[894]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[895]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[896]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[897]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[898]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[899]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[900]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[901]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[902]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[903]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[904]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[905]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[906]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[907]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[908]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[909]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[910]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[911]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[912]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[913]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[914]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[915]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[916]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[917]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[918]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[919]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[920]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[921]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[922]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[923]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[924]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[925]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[926]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[927]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[928]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[929]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[930]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[931]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[932]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[933]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[934]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[935]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[936]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[937]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[938]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[939]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[940]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[941]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[942]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[943]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[944]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[945]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[946]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[947]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[948]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[949]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[950]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[951]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[952]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[953]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[954]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[955]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[956]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[957]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[958]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[959]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[960]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[961]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[962]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[963]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[964]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[965]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[966]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[967]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[968]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[969]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[970]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[971]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[972]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[973]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[974]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[975]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[976]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[977]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[978]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[979]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[980]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[981]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[982]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[983]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[984]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[985]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[986]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[987]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[988]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[989]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[990]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[991]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[992]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[993]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[994]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[995]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[996]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[997]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[998]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[999]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1000]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1001]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1002]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1003]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1004]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1005]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1006]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1007]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1008]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1009]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1010]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1011]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1012]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1013]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1014]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1015]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1016]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1017]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1018]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1019]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1020]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1021]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1022]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1023]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1024]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1025]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1026]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1027]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1028]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1029]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1030]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1031]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1032]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1033]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1034]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1035]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1036]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1037]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1038]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1039]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1040]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1041]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1042]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1043]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1044]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1045]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1046]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1047]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1048]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1049]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1050]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1051]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1052]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1053]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1054]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1055]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1056]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1057]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1058]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1059]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1060]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1061]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1062]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1063]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1064]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1065]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1066]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1067]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1068]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1069]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1070]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1071]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1072]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1073]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1074]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1075]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1076]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1077]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1078]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1079]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1080]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1081]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1082]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1083]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1084]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1085]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1086]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1087]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1088]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1089]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1090]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1091]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1092]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1093]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1094]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1095]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1096]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1097]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1098]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1099]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1100]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1101]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1102]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1103]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1104]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1105]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1106]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1107]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1108]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1109]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1110]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1111]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1112]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1113]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1114]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1115]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1116]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1117]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1118]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1119]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1120]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1121]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1122]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1123]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1124]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1125]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1126]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1127]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1128]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1129]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1130]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1131]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1132]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1133]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1134]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1135]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1136]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1137]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1138]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1139]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1140]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1141]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1142]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1143]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1144]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1145]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1146]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1147]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1148]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1149]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1150]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1151]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1152]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1153]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1154]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1155]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1156]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1157]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1158]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1159]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1160]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1161]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1162]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1163]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1164]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1165]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1166]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr ".pt[1167]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1168]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1169]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1170]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1171]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1172]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1173]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1174]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1175]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1176]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1177]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1178]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1179]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1180]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1181]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1182]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1183]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1184]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1185]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1186]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1187]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1188]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1189]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1190]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1191]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1192]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1193]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1194]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1195]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1196]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1197]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1198]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1199]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1200]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1201]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1202]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1203]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1204]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1205]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1206]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1207]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1208]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1209]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1210]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1211]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1212]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1213]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1214]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1215]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1216]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1217]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1218]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1219]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1220]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1221]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1222]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1223]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1224]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1225]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1226]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1227]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1228]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1229]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1230]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1231]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1232]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1233]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1234]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1235]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1236]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1237]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1238]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1239]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1240]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1241]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1242]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1243]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1244]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1245]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1246]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1247]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1248]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1249]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1250]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1251]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1252]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1253]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1254]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1255]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1256]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1257]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1258]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1259]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1260]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1261]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1262]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1263]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1264]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1265]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1266]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1267]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1268]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1269]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1270]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1271]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1272]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1273]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1274]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1275]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1276]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1277]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1278]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1279]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1280]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1281]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1282]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1283]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1284]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1285]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1286]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1287]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1288]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1289]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1290]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1291]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1292]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1293]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1294]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1295]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1296]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1297]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1298]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1299]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1300]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1301]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1302]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1303]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1304]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1305]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1306]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1307]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1308]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1309]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1310]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1311]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1312]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1313]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1314]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1315]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1316]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1317]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1318]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1319]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1320]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1321]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1322]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1323]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1324]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1325]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1326]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1327]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1328]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1329]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1330]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1331]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1332]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1333]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1334]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1335]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1336]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1337]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1338]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1339]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1340]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1341]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1342]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1343]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1344]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1345]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1346]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1347]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1348]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1349]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1350]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1351]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1352]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1353]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1354]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1355]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1356]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1357]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1358]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1359]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1360]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1361]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1362]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1363]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1364]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1365]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1366]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1367]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1368]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1369]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1370]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1371]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1372]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1373]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1374]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1375]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1376]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1377]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1378]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1379]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1380]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1381]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1382]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1383]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1384]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1385]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1386]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1387]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1388]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1389]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1390]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1391]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1392]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1393]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1394]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1395]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1396]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1397]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1398]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1399]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1400]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1401]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1402]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1403]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1404]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1405]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1406]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1407]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1408]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1409]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1410]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1411]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1412]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1413]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1414]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1415]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1416]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1417]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1418]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1419]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1420]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1421]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1422]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1423]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1424]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1425]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1426]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1427]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1428]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1429]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1430]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1431]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1432]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1433]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1434]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1435]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1436]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1437]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1438]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1439]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1440]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1441]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1442]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1443]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1444]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1445]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1446]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1447]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1448]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1449]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1450]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1451]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1452]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1453]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1454]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1455]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1456]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1457]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1458]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1459]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1460]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1461]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1462]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1463]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1464]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1465]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1466]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1467]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1468]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1469]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1470]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1471]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1472]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1473]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1474]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1475]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1476]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1477]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1478]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1479]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1480]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1481]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1482]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1483]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1484]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1485]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1486]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1487]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1488]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1489]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1490]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1491]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1492]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1493]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1494]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1495]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1496]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1497]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1498]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1499]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1500]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1501]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1502]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1503]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1504]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1505]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1506]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1507]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1508]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1509]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1510]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1511]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1512]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1513]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1514]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1515]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1516]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1517]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1518]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1519]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1520]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1521]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1522]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1523]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1524]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1525]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1526]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1527]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1528]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1529]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1530]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1531]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1532]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1533]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1534]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1535]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1536]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1537]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1538]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1539]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1540]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1541]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1542]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1543]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1544]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1545]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1546]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1547]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1548]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1549]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1550]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1551]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1552]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1553]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1554]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1555]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1556]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1557]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1558]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1559]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1560]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1561]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1562]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1563]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1564]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1565]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1566]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1567]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1568]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1569]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1570]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1571]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1572]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1573]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1574]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1575]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1576]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1577]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1578]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1579]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1580]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1581]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1582]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1583]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1584]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1585]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1586]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1587]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1588]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1589]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1590]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1591]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1592]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1593]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1594]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1595]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1596]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1597]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1598]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1599]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1600]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1601]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1602]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1603]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1604]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1605]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1606]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1607]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1608]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1609]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1610]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1611]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1612]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1613]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1614]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1615]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1616]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1617]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1618]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1619]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1620]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1621]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1622]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1623]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1624]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1625]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1626]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1627]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1628]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1629]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1630]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1631]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1632]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1633]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1634]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1635]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1636]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1637]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1638]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1639]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1640]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1641]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1642]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1643]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1644]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1645]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1646]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1647]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1648]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1649]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1650]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1651]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1652]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1653]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1654]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1655]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1656]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1657]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1658]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1659]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1660]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1661]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1662]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1663]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1664]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1665]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1666]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1667]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1668]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1669]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1670]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1671]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1672]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1673]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1674]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1675]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1676]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1677]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1678]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1679]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1680]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1681]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1682]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1683]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1684]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1685]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1686]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1687]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1688]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1689]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1690]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1691]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1692]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1693]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1694]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1695]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1696]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1697]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1698]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1699]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1700]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1701]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1702]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1703]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1704]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1705]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1706]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1707]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1708]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1709]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1710]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1711]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1712]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1713]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1714]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1715]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1716]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1717]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1718]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1719]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1720]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1721]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1722]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1723]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1724]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1725]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1726]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1727]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1728]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1729]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1730]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1731]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1732]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1733]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1734]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1735]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1736]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1737]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1738]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1739]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1740]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1741]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1742]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1743]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1744]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1745]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1746]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1747]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1748]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1749]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1750]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1751]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1752]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1753]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1754]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1755]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1756]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1757]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1758]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1759]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1760]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1761]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1762]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1763]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1764]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1765]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1766]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1767]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1768]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1769]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1770]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1771]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1772]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1773]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1774]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1775]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1776]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1777]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1778]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1779]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1780]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1781]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1782]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1783]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1784]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1785]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1786]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1787]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1788]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1789]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1790]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1791]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1792]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1793]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1794]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1795]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1796]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1797]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1798]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1799]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1800]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1801]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1802]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1803]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1804]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1805]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1806]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1807]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1808]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1809]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1810]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1811]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1812]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1813]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1814]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1815]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1816]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1817]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1818]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1819]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1820]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1821]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1822]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1823]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1824]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1825]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1826]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1827]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1828]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1829]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1830]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1831]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1832]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1833]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1834]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1835]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1836]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1837]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1838]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1839]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1840]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1841]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1842]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1843]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1844]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1845]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1846]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1847]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1848]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1849]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1850]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1851]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1852]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1853]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1854]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1855]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1856]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1857]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1858]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1859]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1860]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1861]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1862]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1863]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1864]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1865]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1866]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1867]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1868]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1869]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1870]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1871]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1872]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1873]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1874]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1875]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1876]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1877]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1878]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1879]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1880]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1881]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1882]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1883]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1884]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1885]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1886]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1887]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1888]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1889]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1890]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1891]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1892]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1893]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1894]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1895]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1896]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1897]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1898]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1899]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1900]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1901]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1902]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1903]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1904]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1905]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1906]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1907]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1908]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1909]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1910]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1911]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1912]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1913]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1914]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1915]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1916]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1917]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1918]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1919]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1920]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1921]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1922]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1923]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1924]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1925]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1926]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1927]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1928]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1929]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1930]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1931]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1932]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1933]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1934]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1935]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1936]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1937]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1938]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1939]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1940]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1941]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1942]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1943]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1944]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1945]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1946]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1947]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1948]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1949]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1950]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1951]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1952]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1953]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1954]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1955]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1956]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1957]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1958]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1959]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1960]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1961]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1962]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1963]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1964]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1965]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1966]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1967]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1968]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1969]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1970]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1971]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1972]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1973]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1974]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1975]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1976]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1977]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1978]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1979]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1980]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1981]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1982]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1983]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1984]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1985]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1986]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1987]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1988]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1989]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1990]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1991]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1992]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1993]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1994]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1995]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1996]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1997]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1998]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[1999]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2000]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2001]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2002]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2003]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2004]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2005]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2006]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2007]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2008]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2009]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2010]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2011]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2012]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2013]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2014]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2015]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2016]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2017]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2018]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2019]" -type "float3" -0.0065666465 0 -0.012312461 ;
	setAttr ".pt[2044]" -type "float3" -0.0012312464 0 -0.022572841 ;
	setAttr -s 2045 ".vt";
	setAttr ".vt[0:165]"  0.014755249 0.05771637 0.56251204 0.015029907 0.035766602 0.57592553
		 -0.30402756 0.035766602 0.48991314 -0.29701614 0.05771637 0.47849795 0.52838516 0.05771637 0.21594496
		 0.54070663 0.035766602 0.22122806 0.32994843 0.035766602 0.47576186 0.32244492 0.05771637 0.46464697
		 0.42652512 0.05771637 -0.39525494 0.43646622 0.035766602 -0.40428624 0.58043289 0.035766602 -0.10683152
		 0.56720734 0.05771637 -0.10461448 -0.17177582 0.05771637 -0.5564912 -0.17582703 0.035766602 -0.56930411
		 0.15453339 0.035766602 -0.57666707 0.15102768 0.05771637 -0.56371701 -0.56699371 0.05771637 -0.079264909
		 -0.58029556 0.035766602 -0.08088135 -0.44977188 0.035766602 -0.38446632 -0.43944931 0.05771637 -0.37589845
		 -0.43827438 0.093544006 0.20264085 -0.48357773 0.093544006 -0.069164008 -0.37473679 0.093544006 -0.32232788
		 -0.14628983 0.093544006 -0.4764477 0.12918091 0.093544006 -0.48260576 0.36427307 0.093544006 -0.33883524
		 0.48431778 0.093544006 -0.09078946 0.45119095 0.093544006 0.18276715 0.27544785 0.093544006 0.39500284
		 0.012863159 0.093544006 0.47852391 -0.2531929 0.093544006 0.40680361 0.50378036 -3.8146973e-06 0.20535098
		 0.54076385 -3.8146973e-06 -0.10020634 0.40665436 -3.8146973e-06 -0.37727019 0.14406967 -3.8146973e-06 -0.53782058
		 -0.1636467 -3.8146973e-06 -0.53098035 -0.4188118 -3.8146973e-06 -0.35881829 -0.54035568 -3.8146973e-06 -0.076035738
		 -0.48973846 -3.8146973e-06 0.22755294 -0.28302765 -3.8146973e-06 0.45561197 0.014152527 -3.8146973e-06 0.53571099
		 0.30744553 -3.8146973e-06 0.4424172 -0.5259552 0.035766602 0.24510022 -0.51388168 0.05771637 0.23924063
		 0.014263153 0.093544006 0.54063821 0.31018066 0.093544006 0.44649538 0.015522003 -3.8146973e-06 0.59779936
		 -0.31546783 -3.8146973e-06 0.50860965 0.50829697 0.093544006 0.20729552 0.54560852 0.093544006 -0.10102939
		 0.56082535 -3.8146973e-06 0.22987935 0.34218979 -3.8146973e-06 0.49390975 0.4103241 0.093544006 -0.38058093
		 0.14533615 0.093544006 -0.54258466 0.45267105 -3.8146973e-06 -0.41896027 0.60202789 -3.8146973e-06 -0.11044627
		 -0.16513062 0.093544006 -0.53563321 -0.42256165 0.093544006 -0.36193997 -0.18248367 -3.8146973e-06 -0.5901621
		 0.16025162 -3.8146973e-06 -0.59779942 -0.54522324 0.093544006 -0.076638192 -0.49417114 0.093544006 0.22971438
		 -0.60202789 -3.8146973e-06 -0.083482109 -0.46663284 -3.8146973e-06 -0.3984285 -0.28560257 0.093544006 0.45980135
		 -0.54566193 -3.8146973e-06 0.25462648 0.049057007 0.52212143 0.089855194 0.056091309 0.52212143 -0.055557735
		 0.067562103 0.52212143 -0.044909984 -0.086261749 0.52212143 0.0026118867 0.01379776 0.52212143 -0.073297799
		 -0.010349274 0.52212143 0.10269403 0.028987885 0.52212143 -0.069848031 0.043716431 0.52212143 -0.064867094
		 -0.045608521 0.52212143 -0.060458958 0.061374664 0.52212143 0.080493927 -0.082839966 0.52212143 -0.012471803
		 0.005115509 0.52212143 0.10343552 0.090473175 0.52212143 0.011316938 0.088531494 0.52212143 -0.004176423
		 -0.03181076 0.52212143 -0.067549422 0.071884155 0.52212143 0.069134347 -0.052726746 0.52212143 0.084874257
		 -0.064083099 0.52212143 0.074361831 -0.076839447 0.52212143 -0.026734296 0.035259247 0.52212143 0.096919708
		 0.020477295 0.52212143 0.10151877 -0.085083008 0.52212143 0.03346514 -0.087024689 0.52212143 0.018079294
		 0.089710236 0.52212143 0.026758393 -0.017028809 0.52212143 -0.072120689 -0.0016670227 0.52212143 -0.074063383
		 0.077251434 0.52212143 -0.032645799 0.085357666 0.52212143 -0.019506657 -0.073448181 0.52212143 0.062016077
		 -0.080509186 0.52212143 0.048218869 -0.025432587 0.52212143 0.099246122 -0.039722443 0.52212143 0.093251199
		 0.086288452 0.52212143 0.041868038 0.080287933 0.52212143 0.056130528 -0.068435669 0.52212143 -0.039736263
		 -0.057926178 0.52212143 -0.051123641 -0.1086235 0.54068756 0.018900489 -0.10618973 0.54068756 0.0380086
		 -0.013252258 0.54068756 0.1241026 0.0059394836 0.54068756 0.12503316 0.025047302 0.54068756 0.12262519
		 0.043441772 0.54068756 0.11693057 0.06055069 0.54068756 0.10814396 0.075908661 0.54068756 0.096508183
		 0.08896637 0.54068756 0.082382858 0.099399567 0.54068756 0.066205479 0.11207199 0.54068756 0.010469789
		 0.10969162 0.54068756 -0.0086383186 0.10520172 0.53944397 -0.027499881 0.09551239 0.54027557 -0.044335335
		 0.083545685 0.54068756 -0.059472777 -0.080101013 0.54068756 0.088843063 -0.065979004 0.54068756 0.10192844
		 -0.032028198 0.54068756 0.11980384 0.035507202 0.54068756 -0.090463206 0.10686874 0.54068756 0.048465416
		 -0.039970398 0.54068756 -0.087560289 -0.057102203 0.54068756 -0.07877367 -0.085494995 0.54068756 -0.05301258
		 -0.095920563 0.54068756 -0.036835197 -0.10766602 0.54068756 -0.00031698588 -0.091705322 0.54068756 0.07351283
		 -0.049793243 0.54068756 0.11235931 -0.0024909973 0.54068756 -0.095662884 0.069446564 0.54068756 -0.072558165
		 0.05368042 0.53979874 -0.083810218 0.016723633 0.54068756 -0.094732314 0.1111412 0.54068756 0.029687265
		 -0.10052109 0.54068756 0.056404881 -0.021572113 0.54068756 -0.093254901 -0.072437286 0.54068756 -0.067137897
		 -0.10339355 0.54068756 -0.019095132 -0.062526703 0.52212143 0.017148728 -0.061977386 0.52212143 0.0059244763
		 -0.059486389 0.52212143 -0.0049976194 -0.05513382 0.52212143 -0.015317258 -0.049053192 0.52212143 -0.024734136
		 -0.0414505 0.52212143 -0.032973908 -0.032520294 0.52212143 -0.039736263 -0.022529602 0.52212143 -0.044854373
		 -0.011852264 0.52212143 -0.048166968 -0.00071334839 0.52212143 -0.049592473 0.010482788 0.52212143 -0.049043775
		 -0.045909882 0.52212143 0.057882294 -0.052696228 0.52212143 0.048930697 -0.057815552 0.52212143 0.038966969
		 -0.061130524 0.52212143 0.028263612 0.065998077 0.52212143 0.012221551 0.065452576 0.52212143 0.023417996
		 -0.017932892 0.52212143 0.075894855 -0.0070075989 0.52212143 0.078386247 0.0041847229 0.52212143 0.078933097
		 0.015300751 0.52212143 0.077537246 0.026035309 0.52212143 0.074224658 0.035999298 0.52212143 0.069106542
		 0.04491806 0.52212143 0.06231638 0.052532196 0.52212143 0.054104418 0.062961578 0.52212143 0.034340091
		 0.058631897 0.52212143 0.044687539 0.02148819 0.52212143 -0.046552379;
	setAttr ".vt[166:331]" 0.032138824 0.52212143 -0.042937629 0.064601898 0.52212143 0.00099729933
		 0.06230545 0.52212143 -0.010089778 0.056446075 0.52212143 -0.019588221 0.041114807 0.52212143 -0.036177129
		 0.049411774 0.52212143 -0.028484205 -0.028255463 0.52212143 0.071570136 -0.037696838 0.52212143 0.065493651
		 -0.1086235 0.52212143 0.018928295 -0.10117722 0.52212143 0.018653946 -0.10769272 0.52212143 -0.00031698588
		 -0.10027313 0.52212143 0.00069699623 -0.10342407 0.52212143 -0.01906918 -0.096328735 0.52212143 -0.016796524
		 -0.095947266 0.52212143 -0.036835197 -0.089347839 0.52212143 -0.033329822 -0.085517883 0.52212143 -0.052984774
		 -0.07963562 0.52212143 -0.048413508 -0.072437286 0.52212143 -0.067111947 -0.067424774 0.52212143 -0.061608262
		 -0.057102203 0.52212143 -0.078745864 -0.053161621 0.52212143 -0.072420992 -0.039997101 0.52212143 -0.087560289
		 -0.037174225 0.52212143 -0.080634803 -0.021598816 0.52212143 -0.093225248 -0.020042419 0.52212143 -0.085943848
		 -0.0024909973 0.52212143 -0.095662884 -0.0022163391 0.52212143 -0.088190548 0.016723633 0.52212143 -0.094704509
		 0.015712738 0.52212143 -0.087313741 -0.080101013 0.52212143 0.088870868 -0.074565887 0.52212143 0.083860271
		 -0.091732025 0.52212143 0.07351283 -0.085411072 0.52212143 0.069544025 -0.10052109 0.52212143 0.056404881
		 -0.093650818 0.52212143 0.05358538 -0.098934174 0.52212143 0.036447771 -0.10621262 0.52212143 0.0380086
		 0.11207199 0.52212143 0.010497594 0.104599 0.52212143 0.010770092 0.1111145 0.52212143 0.029713219
		 0.10372162 0.52212143 0.028701087 -0.029785156 0.52212143 0.11271522 -0.032058716 0.52212143 0.11983349
		 -0.012294769 0.52212143 0.11671183 -0.013275146 0.52212143 0.1241026 0.0056648254 0.52212143 0.11758678
		 0.0059394836 0.52212143 0.12506096 0.023460388 0.52212143 0.11534194 0.025047302 0.52212143 0.12262519
		 0.040596008 0.52212143 0.11003105 0.043418884 0.52212143 0.11693057 0.056583405 0.52212143 0.10184688
		 0.06055069 0.52212143 0.10814396 0.07087326 0.52212143 0.091006346 0.075881958 0.52212143 0.096508183
		 0.083053589 0.52212143 0.077839404 0.08896637 0.52212143 0.082410663 0.10686874 0.52212143 0.048465416
		 0.099750519 0.52212143 0.046192758 0.092773438 0.52212143 0.062727906 0.099399567 0.52212143 0.066205479
		 0.035507202 0.52212143 -0.090433545 0.033340454 0.52212143 -0.083317131 0.050369263 0.52212143 -0.077540956
		 0.05368042 0.52212143 -0.083810218 0.10232544 0.52212143 -0.0071868589 0.1096611 0.52212143 -0.0086105131
		 0.098686218 0.52212143 -0.024954729 0.10520172 0.52212143 -0.027499881 0.089294434 0.52212143 -0.040173739
		 0.09551239 0.52212143 -0.044335335 0.078044891 0.52212143 -0.054408431 0.083522797 0.52212143 -0.059472777
		 0.069423676 0.52212143 -0.072558165 0.064743042 0.52212143 -0.066728227 -0.049793243 0.52212143 0.11235931
		 -0.046321869 0.52212143 0.10578974 -0.061401367 0.52212143 0.096042894 -0.065979004 0.52212143 0.10195625
		 -0.049739838 0.58322144 0.1123315 -0.065917969 0.58322144 0.10190064 -0.080043793 0.58322144 0.088817112
		 -0.032001495 0.58322144 0.11977788 0.069477081 0.58322144 -0.072613776 0.083602905 0.58322144 -0.059500583
		 0.053733826 0.58233261 -0.083863981 0.095561981 0.58286667 -0.044363141 0.10525513 0.58203506 -0.02755364
		 0.10971832 0.58322144 -0.0086661242 0.11212921 0.58322144 0.010441983 0.035560608 0.58322144 -0.090489157
		 0.016780853 0.58322144 -0.09476012 0.10692596 0.58322144 0.04843761 0.099452972 0.58322144 0.066175818
		 0.08902359 0.58322144 0.082355052 0.11117172 0.58322144 0.029659459 0.075965881 0.58322144 0.096480377
		 0.060604095 0.58322144 0.10811429 0.043495178 0.58322144 0.11690276 0.025100708 0.58322144 0.12259553
		 0.0059967041 0.58322144 0.12500535 -0.013225555 0.58322144 0.12404884 -0.10046387 0.58322144 0.05634927
		 -0.10615921 0.58322144 0.037952989 -0.1085701 0.58322144 0.018872684 -0.091678619 0.58322144 0.073486879
		 -0.0024414063 0.58322144 -0.09571664 -0.02154541 0.58322144 -0.093280859 -0.03993988 0.58322144 -0.087586239
		 -0.057048798 0.58322144 -0.078799628 -0.072380066 0.58322144 -0.067165703 -0.085468292 0.58322144 -0.053040385
		 -0.095897675 0.58322144 -0.036861151 -0.10337067 0.58322144 -0.019122938 -0.10761261 0.58322144 -0.00037074368
		 -0.10853958 0.60297394 0.018872684 -0.10761261 0.60297394 -0.00037074368 -0.10334015 0.60297394 -0.019150743
		 -0.095867157 0.60297394 -0.036888957 -0.085437775 0.60297394 -0.053040385 -0.072380066 0.60297394 -0.067191653
		 -0.057025909 0.60297394 -0.078827433 -0.039913177 0.60297394 -0.087614045 -0.021514893 0.60297394 -0.093308665
		 -0.0024108887 0.60297394 -0.09571664 0.016811371 0.60297394 -0.09476012 -0.080020905 0.60297394 0.088787451
		 -0.091651917 0.60297394 0.073459074 -0.10044098 0.60297394 0.05634927 -0.10613632 0.60297394 0.037952989
		 0.11215591 0.60297394 0.010414178 0.11119461 0.60297394 0.029631654 -0.031974792 0.60297394 0.11977788
		 -0.013195038 0.60297394 0.12404884 0.0060195923 0.60297394 0.12497941 0.025127411 0.60297394 0.12256958
		 0.043495178 0.60297394 0.11687496 0.060634613 0.60297394 0.10808834 0.075965881 0.60297394 0.096454419
		 0.08902359 0.60297394 0.082329102 0.10695648 0.60297394 0.04841166 0.099479675 0.60297394 0.066149868
		 0.035583496 0.60297394 -0.090516962 0.053764343 0.60208511 -0.083863981 0.10974884 0.60297394 -0.0086920764
		 0.10525513 0.60172653 -0.02755364 0.095561981 0.60261917 -0.044390947 0.083602905 0.60297394 -0.059528396
		 0.069503784 0.60297394 -0.072613776 -0.049739838 0.60297394 0.1123037 -0.065891266 0.60297394 0.10187469
		 -0.13644028 0.60297394 0.019940427 -0.13523102 0.60297394 -0.0041486174 -0.12992477 0.60297394 -0.027664863
		 -0.12055969 0.60297394 -0.049892776 -0.10750198 0.60297394 -0.070150189 -0.091106415 0.60297394 -0.087834641
		 -0.07188797 0.60297394 -0.10242338 -0.050453186 0.60297394 -0.11343075 -0.027431488 0.60297394 -0.12054531
		 -0.0035018921 0.60297394 -0.12358541 0.020587921 0.60297394 -0.1224083 -0.10068512 0.60297394 0.10753965
		 -0.11528015 0.60297394 0.088324025 -0.12628174 0.60297394 0.066887647;
	setAttr ".vt[332:497]" -0.13342667 0.60297394 0.043838538 0.13999557 0.60297394 0.0093742423
		 0.13881683 0.60297394 0.033437334 0.13348007 0.60297394 0.056951724 0.12414169 0.60297394 0.079181492
		 0.1110611 0.60297394 0.099438906 0.09469223 0.60297394 0.11712151 0.075473785 0.60297394 0.13171209
		 0.054035187 0.60297394 0.14271761 0.030986786 0.60297394 0.14986183 0.0070571899 0.60297394 0.15287413
		 0.049682617 0.28834534 0.23647673 -0.016998291 0.60297394 0.15169701 -0.0405159 0.60297394 0.14633051
		 -0.062744141 0.60297394 0.1369952 -0.083000183 0.60297394 0.12393761 0.10424423 0.60297394 -0.078252777
		 0.11924744 0.60255814 -0.059281848 0.13139725 0.6014328 -0.038203239 0.13698196 0.60297394 -0.014551673
		 0.044101715 0.60297394 -0.11704179 0.066875458 0.6018486 -0.10874826 0.086585999 0.60297394 -0.094648898
		 0.12693787 0.021369934 -0.1386691 0.12581635 0.021369934 -0.14521088 0.096191406 0.021369934 -0.16440055
		 0.063728333 0.021369934 -0.17825337 0.029319763 0.021369934 -0.18619098 -0.0059700012 0.021369934 -0.18807991
		 -0.04013443 0.021369934 -0.20792766 -0.045223236 0.021369934 -0.20291705 -0.082286835 0.021369934 -0.19144812
		 -0.11680984 0.021369934 -0.1737099 -0.14772034 0.021369934 -0.15024927 -0.1740799 0.021369934 -0.12180584
		 -0.19512939 0.021369934 -0.08920268 -0.21012878 0.021369934 -0.053424105 -0.21875381 0.021369934 -0.015591608
		 -0.22064209 0.021369934 0.023171453 -0.21579361 0.021369934 0.061660163 -0.20432281 0.021369934 0.098727077
		 -0.18661499 0.021369934 0.13324697 -0.16315842 0.021369934 0.16415213 -0.13468552 0.021369934 0.19051383
		 -0.1020813 0.021369934 0.21153682 -0.066303253 0.021369934 0.22656676 -0.028469086 0.021369934 0.23519026
		 0.01026535 0.021369934 0.23707919 0.048782349 0.021369934 0.23223357 0.085849762 0.021369934 0.22076277
		 0.12036514 0.021369934 0.20305237 0.15127563 0.021369934 0.17956392 0.17763901 0.021369934 0.15112236
		 0.19865799 0.021369934 0.11851735 0.2136879 0.021369934 0.082738772 0.22230911 0.021369934 0.044906273
		 0.22420502 0.021369934 0.0061450694 0.21935272 0.021369934 -0.032343641 0.20788193 0.021369934 -0.069410555
		 0.1901474 0.021369934 -0.10393046 0.16671371 0.021369934 -0.13483748 0.12332535 0.077232361 -0.14200765
		 0.094249725 0.078594208 -0.16073389 0.062416077 0.084941864 -0.17411958 -0.046157837 0.064178467 -0.20718803
		 -0.083930969 0.065544128 -0.19547254 -0.11911011 0.061985016 -0.17740436 -0.15061951 0.068332672 -0.15347844
		 -0.17749786 0.064712524 -0.12448817 -0.19896317 0.071121216 -0.091228791 -0.21429062 0.072486877 -0.054738387
		 -0.22307968 0.07390976 -0.016194066 -0.22499466 0.075271606 0.023336435 -0.22003937 0.071655273 0.062564783
		 -0.20835114 0.07800293 0.10036947 -0.19028091 0.074443817 0.13557154 -0.16638184 0.080791473 0.167081
		 -0.13734055 0.077232361 0.1939636 -0.1041069 0.078594208 0.21537031 -0.067642212 0.079959869 0.23072836
		 -0.02904892 0.086307526 0.23948716 0.010433197 0.087730408 0.2414317 0.049682617 0.089096069 0.23647673
		 0.087486267 0.090457916 0.22478719 0.12266541 0.091880798 0.20672087 0.15419769 0.088264465 0.18279496
		 0.18105698 0.094612122 0.15380469 0.20249176 0.095973969 0.12051565 0.21782303 0.092414856 0.084080867
		 0.22660446 0.098762512 0.04551059 0.22855759 0.10018539 0.0059800893 0.22359467 0.096569061 -0.033248253
		 0.21191025 0.097930908 -0.071052946 0.19384384 0.1043396 -0.10625687 0.16991425 0.10570526 -0.13776635
		 0.14089584 0.10706711 -0.16464894 0.1076622 0.10848999 -0.18608347 0.071174622 0.10985565 -0.20141184
		 0.028713226 0.086307526 -0.18178469 -0.0058059692 0.087730408 -0.18348084 -0.040103912 0.089096069 -0.17915612
		 -0.073116302 0.085475922 -0.16894585 -0.10385895 0.091880798 -0.15315033 -0.13137436 0.088264465 -0.13226451
		 -0.15485764 0.089626312 -0.10688713 -0.17361069 0.091053009 -0.077869058 -0.18700027 0.097400665 -0.045977727
		 -0.194664 0.098762512 -0.012279017 -0.19636154 0.10018539 0.022240886 -0.19203949 0.096569061 0.056514248
		 -0.18182373 0.097930908 0.089528941 -0.16603088 0.1043396 0.12027097 -0.14514542 0.10570526 0.14780977
		 -0.11976624 0.10208511 0.17132416 -0.090751648 0.10848999 0.19004855 -0.058879852 0.10487366 0.20343423
		 -0.025211334 0.10623932 0.21109936 0.0093307495 0.1076622 0.21279736 0.043663025 0.10902405 0.20847264
		 0.076675415 0.1153717 0.19823456 0.10741806 0.11181259 0.182465 0.13495636 0.11816025 0.16157918
		 0.15841675 0.11454391 0.1362018 0.17713928 0.12094879 0.10715778 0.19053268 0.11732864 0.075320199
		 0.19822311 0.1236763 0.041595541 0.19989014 0.12509918 0.0070756339 0.19559479 0.12646484 -0.027197726
		 0.18535614 0.12284851 -0.060212411 0.16958618 0.12427139 -0.090954445 0.14870071 0.12563324 -0.11849325
		 0.12332535 0.1269989 -0.14200765 0.094249725 0.12842178 -0.16073389 0.062416077 0.12978745 -0.17411958
		 0.032604218 0.11122131 -0.2101725 -0.0069007874 0.11258316 -0.212143 -0.046157837 0.11400986 -0.20718803
		 -0.083930969 0.1153717 -0.19547254 -0.11911011 0.11181259 -0.17740436 -0.15061951 0.11816025 -0.15347844
		 -0.17749786 0.11952591 -0.12448817 -0.19896317 0.11590576 -0.091228791 -0.21429062 0.11732864 -0.054738387
		 -0.22307968 0.1236763 -0.016194066 -0.22499466 0.12509918 0.023336435 -0.22003937 0.12646484 0.062564783
		 -0.20835114 0.12284851 0.10036947 -0.19028091 0.12427139 0.13557154 -0.16638184 0.13061905 0.167081
		 -0.13734055 0.1269989 0.1939636 -0.1041069 0.13334656 0.21537031 -0.067642212 0.13476944 0.23072836
		 -0.02904892 0.1361351 0.23948716 0.010433197 0.13251495 0.2414317 0.049682617 0.13393784 0.23647673
		 0.087486267 0.1353035 0.22478719 0.12266541 0.13666916 0.20672087 0.15419769 0.13809204 0.18279496
		 0.18105698 0.1444397 0.15380469 0.20249176 0.14081955 0.12051565 0.21782303 0.14224243 0.084080867
		 0.22660446 0.14859009 0.04551059 0.22855759 0.14995575 0.0059800893 0.22359467 0.15137863 -0.033248253
		 0.21191025 0.1477623 -0.071052946 0.19384384 0.15410614 -0.10625687;
	setAttr ".vt[498:663]" 0.16991425 0.15054703 -0.13776635 0.14089584 0.15689468 -0.16464894
		 0.1076622 0.15826035 -0.18608347 0.071174622 0.15968323 -0.20141184 0.028713226 0.1361351 -0.18178469
		 -0.0058059692 0.13749695 -0.18348084 -0.040103912 0.13393784 -0.17915612 -0.073116302 0.14028549 -0.16894585
		 -0.10385895 0.14165115 -0.15315033 -0.13137436 0.14307404 -0.13226451 -0.15485764 0.1394577 -0.10688713
		 -0.17361069 0.14081955 -0.077869058 -0.18700027 0.14224243 -0.045977727 -0.194664 0.14859009 -0.012279017
		 -0.19636154 0.14995575 0.022240886 -0.19203949 0.14639664 0.056514248 -0.18182373 0.1477623 0.089528941
		 -0.16603088 0.14912415 0.12027097 -0.14514542 0.15553284 0.14780977 -0.11976624 0.15689468 0.17132416
		 -0.090751648 0.15826035 0.19004855 -0.058879852 0.15470123 0.20343423 -0.025211334 0.16104889 0.21109936
		 0.0093307495 0.15742874 0.21279736 0.043663025 0.15885162 0.20847264 0.076675415 0.16021729 0.19823456
		 0.10741806 0.16158295 0.182465 0.13495636 0.1679306 0.16155137 0.15841675 0.16437149 0.1362018
		 0.17713928 0.17071533 0.10715778 0.19053268 0.17214203 0.075320199 0.19822311 0.16852188 0.041595541
		 0.19989014 0.16988754 0.0070756339 0.19559479 0.17124939 -0.027197726 0.18535614 0.17765808 -0.060212411
		 0.16958618 0.17908096 -0.090954445 0.14870071 0.18044662 -0.11849325 0.12332535 0.17682648 -0.14200765
		 0.094249725 0.18317413 -0.16073389 0.062416077 0.17961502 -0.17411958 0.032604218 0.16104889 -0.2101725
		 -0.0069007874 0.15742874 -0.212143 -0.046157837 0.16383743 -0.20718803 -0.083930969 0.16519928 -0.19547254
		 -0.11911011 0.16656494 -0.17740436 -0.15061951 0.16300583 -0.15347844 -0.17749786 0.16437149 -0.12448817
		 -0.19896317 0.17071533 -0.091228791 -0.21429062 0.17214203 -0.054738387 -0.22307968 0.16852188 -0.016194066
		 -0.22499466 0.17486954 0.023336435 -0.22003937 0.17124939 0.062564783 -0.20835114 0.17765808 0.10036947
		 -0.19028091 0.17908096 0.13557154 -0.16638184 0.18044662 0.167081 -0.13734055 0.18180847 0.1939636
		 -0.1041069 0.18317413 0.21537031 -0.067642212 0.17961502 0.23072836 -0.02904892 0.18596268 0.23948716
		 0.010433197 0.18732452 0.2414317 0.049682617 0.18376541 0.23647673 0.087486267 0.18513107 0.22478719
		 0.12266541 0.19147873 0.20672087 0.15419769 0.19290161 0.18279496 0.18105698 0.18928528 0.15380469
		 0.20249176 0.19064713 0.12051565 0.21782303 0.19201279 0.084080867 0.22660446 0.19841766 0.04551059
		 0.22855759 0.19480133 0.0059800893 0.22359467 0.20114899 -0.033248253 0.21191025 0.19758987 -0.071052946
		 0.19384384 0.20393753 -0.10625687 0.16991425 0.20529938 -0.13776635 0.14089584 0.20174026 -0.16464894
		 0.1076622 0.20310593 -0.18608347 0.071174622 0.20446777 -0.20141184 0.028713226 0.18596268 -0.18178469
		 -0.0058059692 0.18732452 -0.18348084 -0.040103912 0.18376541 -0.17915612 -0.073116302 0.18513107 -0.16894585
		 -0.10385895 0.19147873 -0.15315033 -0.13137436 0.19290161 -0.13226451 -0.15485764 0.19426727 -0.10688713
		 -0.17361069 0.19563293 -0.077869058 -0.18700027 0.19705582 -0.045977727 -0.194664 0.19343567 -0.012279017
		 -0.19636154 0.19978333 0.022240886 -0.19203949 0.19622421 0.056514248 -0.18182373 0.20257187 0.089528941
		 -0.16603088 0.20393753 0.12027097 -0.14514542 0.20037842 0.14780977 -0.11976624 0.20174026 0.17132416
		 -0.090751648 0.20808792 0.19004855 -0.058879852 0.20945358 0.20343423 -0.025211334 0.20589447 0.21109936
		 0.0093307495 0.20725632 0.21279736 0.043663025 0.21366501 0.20847264 0.076675415 0.21004486 0.19823456
		 0.10741806 0.21639252 0.182465 0.13495636 0.21775818 0.16155137 0.15841675 0.21419907 0.1362018
		 0.17713928 0.21556091 0.10715778 0.19053268 0.22190857 0.075320199 0.19822311 0.21834946 0.041595541
		 0.19989014 0.22469711 0.0070756339 0.19559479 0.22108078 -0.027197726 0.18535614 0.22250366 -0.060212411
		 0.16958618 0.22885132 -0.090954445 0.14870071 0.23021317 -0.11852106 0.12332535 0.23163605 -0.14200765
		 0.094249725 0.22801971 -0.16073389 0.062416077 0.22938538 -0.17411958 0.032604218 0.21087646 -0.2101725
		 -0.0069007874 0.20725632 -0.212143 -0.046157837 0.21366501 -0.20718803 -0.083930969 0.21502686 -0.19547254
		 -0.11911011 0.21639252 -0.17740436 -0.15061951 0.21277237 -0.15347844 -0.17749786 0.21918106 -0.12448817
		 -0.19896317 0.21556091 -0.091228791 -0.21429062 0.21692657 -0.054738387 -0.22307968 0.21834946 -0.016194066
		 -0.22499466 0.22469711 0.023336435 -0.22003937 0.22606277 0.062564783 -0.20835114 0.22250366 0.10036947
		 -0.19028091 0.22885132 0.13557154 -0.16638184 0.23021317 0.167081 -0.13734055 0.22665405 0.1939636
		 -0.1041069 0.22801971 0.21537031 -0.067642212 0.22938538 0.23072836 -0.02904892 0.23080826 0.23948716
		 0.010433197 0.23715591 0.2414317 0.049682617 0.23851776 0.23647673 0.087486267 0.23495865 0.22478719
		 0.12266541 0.2413063 0.20672087 0.15419769 0.23768997 0.18279496 0.18105698 0.24409485 0.15380469
		 0.20249176 0.2404747 0.12051565 0.21782303 0.24184036 0.084080867 0.22660446 0.24320602 0.04551059
		 0.22855759 0.2496109 0.0059800893 0.22359467 0.25097656 -0.033248253 0.21191025 0.24741745 -0.071052946
		 0.19384384 0.25376511 -0.10625687 0.16991425 0.25512695 -0.13776635 0.14089584 0.25649261 -0.16464894
		 0.1076622 0.2579155 -0.18608347 0.071174622 0.25429916 -0.20141184 0.028713226 0.23080826 -0.18178469
		 -0.0058059692 0.23715591 -0.18348084 -0.040103912 0.2335968 -0.17915612 -0.073116302 0.23994064 -0.16894585
		 -0.10385895 0.23632431 -0.15315033 -0.13137436 0.23768997 -0.13226451 -0.15485764 0.23905182 -0.10688713
		 -0.17361069 0.24546051 -0.077869058 -0.18700027 0.24682236 -0.045977727 -0.194664 0.24824524 -0.012279017
		 -0.19636154 0.24462891 0.022240886 -0.19203949 0.24599457 0.056514248 -0.18182373 0.25233841 0.089528941
		 -0.16603088 0.2487793 0.12027097 -0.14514542 0.25512695 0.14780977 -0.11976624 0.25649261 0.17132416
		 -0.090751648 0.2579155 0.19004855 -0.058879852 0.25928116 0.20343423;
	setAttr ".vt[664:829]" -0.025211334 0.26070404 0.21109936 0.0093307495 0.25708389 0.21279736
		 0.043663025 0.25844955 0.20847264 0.076675415 0.26485443 0.19823456 0.10741806 0.26622009 0.182465
		 0.13495636 0.26758575 0.16157918 0.15841675 0.2689476 0.1362018 0.17713928 0.26538849 0.10715778
		 0.19053268 0.26675415 0.075320199 0.19822311 0.27310181 0.041595541 0.19989014 0.26954269 0.0070756339
		 0.19559479 0.27090836 -0.027197726 0.18535614 0.2772522 -0.060212411 0.16958618 0.27867889 -0.090954445
		 0.14870071 0.28004074 -0.11852106 0.12332535 0.27642441 -0.14200765 0.094249725 0.27784729 -0.16073389
		 0.062416077 0.27921295 -0.17411958 0.032604218 0.26070404 -0.2101725 -0.0069007874 0.2620697 -0.212143
		 -0.046157837 0.25844955 -0.20718803 -0.083930969 0.26485443 -0.19547254 -0.11911011 0.2612381 -0.17740436
		 -0.15061951 0.26758575 -0.15347844 -0.17749786 0.2689476 -0.12448817 -0.19896317 0.2703743 -0.091228791
		 -0.21429062 0.27173615 -0.054738387 -0.22307968 0.27310181 -0.016194066 -0.22499466 0.27452469 0.023336435
		 -0.22003937 0.27589035 0.062564783 -0.20835114 0.2722702 0.10036947 -0.19028091 0.27867889 0.13557154
		 -0.16638184 0.28004074 0.167081 -0.13734055 0.27642441 0.1939636 -0.1041069 0.28282928 0.21537031
		 -0.067642212 0.27921295 0.23072836 -0.02904892 0.2805748 0.23948716 0.010433197 0.28199768 0.2414317
		 0.087486267 0.284729 0.22478719 0.12266541 0.29107666 0.20672087 0.15419769 0.29249954 0.18279496
		 0.18105698 0.28894043 0.15380469 0.20249176 0.29528809 0.12051565 0.21782303 0.29664993 0.084080867
		 0.22660446 0.29801559 0.04551059 0.22855759 0.29445648 0.0059800893 0.22359467 0.29582214 -0.033248253
		 0.21191025 0.30222702 -0.071052946 0.19384384 0.30359268 -0.10625687 0.16991425 0.30495453 -0.13776635
		 0.14089584 0.30632019 -0.16464894 0.1076622 0.30276108 -0.18608347 0.071174622 0.30412674 -0.20141184
		 0.028713226 0.2805748 -0.18178469 -0.0058059692 0.28199768 -0.18348084 -0.040103912 0.28834534 -0.17915612
		 -0.073116302 0.289711 -0.16894585 -0.10385895 0.28615189 -0.15315033 -0.13137436 0.29249954 -0.13226451
		 -0.15485764 0.28894043 -0.10688713 -0.17361069 0.29528809 -0.077869058 -0.18700027 0.29664993 -0.045977727
		 -0.194664 0.29801559 -0.012279017 -0.19636154 0.29943848 0.022240886 -0.19203949 0.30080414 0.056514248
		 -0.18182373 0.29718399 0.089528941 -0.16603088 0.30359268 0.12027097 -0.14514542 0.30495453 0.14780977
		 -0.11976624 0.30632019 0.17132416 -0.090751648 0.30774307 0.19004855 -0.058879852 0.30910873 0.20343423
		 -0.025211334 0.3104744 0.21109936 0.0093307495 0.31183624 0.21279736 0.043663025 0.30827713 0.20847264
		 0.076675415 0.30964279 0.19823456 0.10741806 0.31604767 0.182465 0.13495636 0.31243134 0.16157918
		 0.15841675 0.31877899 0.1362018 0.17713928 0.32020187 0.10715778 0.19053268 0.31658173 0.075320199
		 0.19822311 0.31794739 0.041595541 0.19989014 0.32429504 0.0070756339 0.19559479 0.32073593 -0.027197726
		 0.18535614 0.32708359 -0.060212411 0.16958618 0.32850647 -0.090954445 0.14870071 0.32488632 -0.11849325
		 0.12332535 0.33123398 -0.14200765 0.094249725 0.33259964 -0.16073389 0.062416077 0.33402252 -0.17411958
		 0.032604218 0.30554962 -0.2101725 -0.0069007874 0.31183624 -0.212143 -0.046157837 0.31325912 -0.20718803
		 -0.083930969 0.31462479 -0.19547254 -0.11911011 0.31604767 -0.17740436 -0.15061951 0.31741333 -0.15347844
		 -0.17749786 0.31379318 -0.12448817 -0.19896317 0.31515884 -0.091228791 -0.21429062 0.32156372 -0.054738387
		 -0.22307968 0.32292938 -0.016194066 -0.22499466 0.31937027 0.023336435 -0.22003937 0.32073593 0.062564783
		 -0.20835114 0.32209778 0.10036947 -0.19028091 0.32850647 0.13557154 -0.16638184 0.32986832 0.167081
		 -0.13734055 0.32625198 0.1939636 -0.1041069 0.33259964 0.21537031 -0.067642212 0.33402252 0.23072836
		 -0.02904892 0.33040237 0.23948716 0.010433197 0.33681107 0.2414317 0.049682617 0.33817291 0.23647673
		 0.087486267 0.33455658 0.22478719 0.12266541 0.34090424 0.20672087 0.15419769 0.33734512 0.18279496
		 0.18105698 0.33870697 0.15380469 0.20249176 0.34013367 0.12051565 0.21782303 0.34149551 0.084080867
		 0.22660446 0.34784317 0.04551059 0.22855759 0.34422684 0.0059800893 0.22359467 0.34564972 -0.033248253
		 0.21191025 0.34701157 -0.071052946 0.19384384 0.34837723 -0.10625687 0.16991425 0.3547821 -0.13776635
		 0.14089584 0.35116577 -0.16464894 0.1076622 0.35253143 -0.18608347 0.071174622 0.35887527 -0.20141184
		 0.028713226 0.33538818 -0.18178469 -0.0058059692 0.33681107 -0.18348084 -0.040103912 0.33319092 -0.17915612
		 -0.073116302 0.33455658 -0.16894585 -0.10385895 0.33591843 -0.15315033 -0.13137436 0.33734512 -0.13226451
		 -0.15485764 0.33870697 -0.10688713 -0.17361069 0.34013367 -0.077869058 -0.18700027 0.34647751 -0.045977727
		 -0.194664 0.34286118 -0.012279017 -0.19636154 0.34422684 0.022240886 -0.19203949 0.34564972 0.056514248
		 -0.18182373 0.35199738 0.089528941 -0.16603088 0.34837723 0.12027097 -0.14514542 0.3547821 0.14780977
		 -0.11976624 0.35116577 0.17132416 -0.090751648 0.35258865 0.19004855 -0.058879852 0.35887527 0.20343423
		 -0.025211334 0.35531616 0.21109936 0.0093307495 0.35674286 0.21279736 0.043663025 0.3630867 0.20847264
		 0.076675415 0.36445236 0.19823456 0.10741806 0.36083603 0.182465 0.13495636 0.36219788 0.16157918
		 0.15841675 0.36362076 0.1362018 0.17713928 0.36498642 0.10715778 0.19053268 0.3664093 0.075320199
		 0.19822311 0.36777496 0.041595541 0.19989014 0.36914063 0.0070756339 0.19559479 0.37548447 -0.027197726
		 0.18535614 0.37691116 -0.060212411 0.16958618 0.37329102 -0.090954445 0.14870071 0.3747139 -0.11852106
		 0.12332535 0.37607956 -0.14200765 0.094249725 0.38242722 -0.16073389 0.062416077 0.3838501 -0.17411958
		 0.032604218 0.35531616 -0.2101725 -0.0069007874 0.36166382 -0.212143 -0.046157837 0.3630867 -0.20718803
		 -0.083930969 0.36445236 -0.19547254 -0.11911011 0.36083603 -0.17740436;
	setAttr ".vt[830:995]" -0.15061951 0.36219788 -0.15347844 -0.17749786 0.36860657 -0.12448817
		 -0.19896317 0.36498642 -0.091228791 -0.21429062 0.3664093 -0.054738387 -0.22307968 0.36777496 -0.016194066
		 -0.22499466 0.36914063 0.023336435 -0.22003937 0.37056351 0.062564783 -0.20835114 0.37691116 0.10036947
		 -0.19028091 0.37827301 0.13557154 -0.16638184 0.3747139 0.167081 -0.13734055 0.38106155 0.1939636
		 -0.1041069 0.37744522 0.21537031 -0.067642212 0.3838501 0.23072836 -0.02904892 0.38022995 0.23948716
		 0.010433197 0.38657761 0.2414317 0.049682617 0.38800049 0.23647673 0.087486267 0.38936615 0.22478719
		 0.12266541 0.39073181 0.20672087 0.15419769 0.39209366 0.18279496 0.18105698 0.38853455 0.15380469
		 0.20249176 0.3948822 0.12051565 0.21782303 0.39624786 0.084080867 0.22660446 0.39268875 0.04551059
		 0.22855759 0.39903641 0.0059800893 0.22359467 0.40039825 -0.033248253 0.21191025 0.39683914 -0.071052946
		 0.19384384 0.3982048 -0.10625687 0.16991425 0.40461349 -0.13776635 0.14089584 0.40597534 -0.16464894
		 0.1076622 0.407341 -0.18608347 0.071174622 0.40378189 -0.20141184 0.028713226 0.38521576 -0.18178469
		 -0.0058059692 0.38159561 -0.18348084 -0.040103912 0.38800049 -0.17915612 -0.073116302 0.38936615 -0.16894585
		 -0.10385895 0.39073181 -0.15315033 -0.13137436 0.3871727 -0.13226451 -0.15485764 0.39352036 -0.10688713
		 -0.17361069 0.3948822 -0.077869058 -0.18700027 0.39132309 -0.045977727 -0.194664 0.39767075 -0.012279017
		 -0.19636154 0.39903641 0.022240886 -0.19203949 0.39541626 0.056514248 -0.18182373 0.40182495 0.089528941
		 -0.16603088 0.3982048 0.12027097 -0.14514542 0.40461349 0.14780977 -0.11976624 0.40597534 0.17132416
		 -0.090751648 0.40235901 0.19004855 -0.058879852 0.40378189 0.20343423 -0.025211334 0.40514374 0.21109936
		 0.0093307495 0.41149139 0.21279736 0.043663025 0.41285706 0.20847264 0.076675415 0.41427994 0.19823456
		 0.10741806 0.4156456 0.182465 0.13495636 0.41700745 0.16157918 0.15841675 0.41843414 0.1362018
		 0.17713928 0.41979599 0.10715778 0.19053268 0.41617966 0.075320199 0.19822311 0.42258453 0.041595541
		 0.19989014 0.4189682 0.0070756339 0.19559479 0.42537308 -0.027197726 0.18535614 0.42673874 -0.060212411
		 0.16958618 0.42810059 -0.090954445 0.14870071 0.42454147 -0.11849325 0.12332535 0.43088913 -0.14200765
		 0.094249725 0.43225479 -0.16073389 0.062416077 0.43362045 -0.17411958 0.032604218 0.41012955 -0.2101725
		 -0.0069007874 0.41149139 -0.212143 -0.046157837 0.41285706 -0.20718803 -0.083930969 0.41427994 -0.19547254
		 -0.11911011 0.4156456 -0.17740436 -0.15061951 0.41202545 -0.15347844 -0.17749786 0.41344833 -0.12448817
		 -0.19896317 0.41979599 -0.091228791 -0.21429062 0.41617966 -0.054738387 -0.22307968 0.41760254 -0.016194066
		 -0.22499466 0.4239502 0.023336435 -0.22003937 0.42537308 0.062564783 -0.20835114 0.42175293 0.10036947
		 -0.19028091 0.42311859 0.13557154 -0.16638184 0.42946625 0.167081 -0.13734055 0.43088913 0.1939636
		 -0.1041069 0.43225479 0.21537031 -0.067642212 0.43362045 0.23072836 -0.02904892 0.43000031 0.23948716
		 0.010433197 0.43640518 0.2414317 0.049682617 0.43777084 0.23647673 0.087486267 0.43421173 0.22478719
		 0.12266541 0.44055939 0.20672087 0.15419769 0.43693924 0.18279496 0.18105698 0.44334793 0.15380469
		 0.20249176 0.44470978 0.12051565 0.21782303 0.44607544 0.084080867 0.22660446 0.44749832 0.04551059
		 0.22855759 0.44886398 0.0059800893 0.22359467 0.45022964 -0.033248253 0.21191025 0.45165253 -0.071052946
		 0.19384384 0.44803238 -0.10625687 0.16991425 0.44939804 -0.13776635 0.14089584 0.45075989 -0.16464894
		 0.1076622 0.45716858 -0.18608347 0.071174622 0.45853424 -0.20141184 0.028713226 0.43000031 -0.18178469
		 -0.0058059692 0.43640518 -0.18348084 -0.040103912 0.43278885 -0.17915612 -0.073116302 0.43919373 -0.16894585
		 -0.10385895 0.43557739 -0.15315033 -0.13137436 0.44198227 -0.13226451 -0.15485764 0.43836594 -0.10688713
		 -0.17361069 0.43972778 -0.077869058 -0.18700027 0.44109344 -0.045977727 -0.194664 0.44251633 -0.012279017
		 -0.19636154 0.44886398 0.022240886 -0.19203949 0.44524384 0.056514248 -0.18182373 0.45165253 0.089528941
		 -0.16603088 0.45301437 0.12027097 -0.14514542 0.45438004 0.14780977 -0.11976624 0.45580292 0.17132416
		 -0.090751648 0.45716858 0.19004855 -0.058879852 0.45859146 0.20343423 -0.025211334 0.45497513 0.21109936
		 0.0093307495 0.46131897 0.21279736 0.043663025 0.45770264 0.20847264 0.076675415 0.45912552 0.19823456
		 0.10741806 0.46547318 0.182465 0.13495636 0.46185303 0.16155137 0.15841675 0.46820068 0.1362018
		 0.17713928 0.46962357 0.10715778 0.19053268 0.47098923 0.075320199 0.19822311 0.47241211 0.041595541
		 0.19989014 0.47377777 0.0070756339 0.19559479 0.47514343 -0.027197726 0.18535614 0.47656631 -0.060212411
		 0.16958618 0.47792816 -0.090954445 0.14870071 0.47929382 -0.11852106 0.12332535 0.48065948 -0.14200765
		 0.094249725 0.48202133 -0.16073389 0.062416077 0.47846222 -0.17411958 0.032604218 0.45995712 -0.2101725
		 -0.0069007874 0.45633698 -0.212143 -0.046157837 0.46268463 -0.20718803 -0.083930969 0.46405029 -0.19547254
		 -0.11911011 0.46049118 -0.17740436 -0.15061951 0.46683884 -0.15347844 -0.17749786 0.46820068 -0.12448817
		 -0.19896317 0.46464157 -0.091228791 -0.21429062 0.47098923 -0.054738387 -0.22307968 0.46737289 -0.016194066
		 -0.22499466 0.47377777 0.023336435 -0.22003937 0.47015762 0.062564783 -0.20835114 0.47656631 0.10036947
		 -0.19028091 0.47792816 0.13557154 -0.16638184 0.47929382 0.167081 -0.13734055 0.48065948 0.1939636
		 -0.1041069 0.48202133 0.21537031 -0.067642212 0.48344803 0.23072836 -0.02904892 0.48480988 0.23948716
		 0.010433197 0.48623276 0.2414317 0.049682617 0.48759842 0.23647673 0.087486267 0.48398209 0.22478719
		 0.12266541 0.48540497 0.20672087 0.15419769 0.48676682 0.18279496 0.18105698 0.49317551 0.15380469
		 0.20249176 0.49453735 0.12051565 0.21782303 0.49092102 0.084080867;
	setAttr ".vt[996:1161]" 0.22660446 0.49726868 0.04551059 0.22855759 0.49869156 0.0059800893
		 0.22359467 0.49507141 -0.033248253 0.21191025 0.50141907 -0.071052946 0.19384384 0.49785995 -0.10625687
		 0.16991425 0.50420761 -0.13776635 0.14089584 0.50557327 -0.16464894 0.1076622 0.50201416 -0.18608347
		 0.071174622 0.50836182 -0.20141184 0.028713226 0.47988892 -0.18178469 -0.0058059692 0.48623276 -0.18348084
		 -0.040103912 0.48261642 -0.17915612 -0.073116302 0.48398209 -0.16894585 -0.10385895 0.49038696 -0.15315033
		 -0.13137436 0.49175262 -0.13226451 -0.15485764 0.49317551 -0.10688713 -0.17361069 0.49453735 -0.077869058
		 -0.18700027 0.49590302 -0.045977727 -0.194664 0.49726868 -0.012279017 -0.17207718 0.60303497 0.021310324
		 -0.17060089 0.60303497 -0.0089942319 -0.16386414 0.60303497 -0.038559154 -0.1521225 0.60303497 -0.066509485
		 -0.13566971 0.60303497 -0.091994375 -0.1150856 0.60303497 -0.11425009 -0.090911865 0.60303497 -0.13259077
		 -0.063949585 0.60303497 -0.14644359 -0.034988403 0.60303497 -0.15539519 -0.0048751831 0.60303497 -0.15919901
		 0.025402069 0.60303497 -0.15772161 -0.1271286 0.60303497 0.13152117 -0.14546967 0.60303497 0.10734871
		 -0.15932465 0.60303497 0.080356747 -0.16830444 0.60303497 0.051394284 0.028114319 0.58446503 -0.17723939
		 0.17560959 0.60303497 0.0080340058 0.17416 0.60303497 0.038310751 0.16741943 0.60303497 0.067873821
		 0.15565109 0.60303497 0.09582416 0.13922882 0.60303497 0.1213387 0.11861038 0.60303497 0.14356661
		 0.094467163 0.60303497 0.16190729 0.06747818 0.60303497 0.17575826 0.038486481 0.60303497 0.18470985
		 0.008430481 0.60303497 0.18851553 -0.021873474 0.60303497 0.18703626 -0.051441193 0.60303497 0.18030356
		 -0.079387665 0.60303497 0.16855842 -0.10490036 0.60303497 0.15213449 0.13066101 0.60303497 -0.10217869
		 0.14952087 0.60243988 -0.078336194 0.16479492 0.60107422 -0.05183547 0.17183304 0.60303497 -0.022079615
		 -0.089954376 0.5816803 0.18859708 -0.11965561 0.58031464 0.17118698 -0.14612579 0.57894897 0.14871253
		 -0.16835403 0.57752609 0.12177619 -0.18574142 0.57616043 0.091171332 -0.19762039 0.57479858 0.057719164
		 -0.20352936 0.5733757 0.022513384 -0.20323181 0.57201004 -0.013456127 -0.19665909 0.57064438 -0.049069725
		 -0.18387604 0.5692215 -0.08326152 -0.16520691 0.56785583 -0.11490631 -0.1411705 0.56649399 -0.14302163
		 -0.11237717 0.56507111 -0.166701 -0.079711914 0.56370544 -0.18512323 -0.044101715 0.56233978 -0.19768958
		 -0.0065689087 0.5609169 -0.20387544 0.031673431 0.55955124 -0.20349357 0.05499649 0.60303497 -0.15098706
		 0.083629608 0.60160828 -0.14053024 0.10842896 0.60303497 -0.12281797 0.061454773 0.58304214 -0.1711629
		 0.093513489 0.5816803 -0.15928243 0.12324142 0.58031464 -0.14184453 0.14870071 0.57894897 -0.11852106
		 0.16958618 0.5725441 -0.090954445 0.18535614 0.57616043 -0.060212411 0.19559479 0.56975555 -0.027197726
		 0.19989014 0.5733757 0.0070756339 0.19822311 0.57201004 0.041595541 0.19053268 0.56566238 0.075320199
		 0.17713928 0.5692215 0.10715778 0.15841675 0.56785583 0.1362018 0.13495636 0.56649399 0.16155137
		 0.10741806 0.56507111 0.182465 0.076675415 0.56370544 0.19823456 0.043663025 0.55735779 0.20847264
		 0.0093307495 0.55593491 0.21279736 -0.025211334 0.55456924 0.21109936 -0.058879852 0.5532074 0.20343423
		 -0.090751648 0.55676651 0.19004855 -0.11976624 0.55540085 0.17132416 -0.14514542 0.54905319 0.14780977
		 -0.16603088 0.5526123 0.12027097 -0.18182373 0.55124664 0.089528941 -0.19203949 0.5498848 0.056514248
		 -0.19636154 0.5434761 0.022240886 -0.194664 0.54709625 -0.012279017 -0.18700027 0.54573059 -0.045977727
		 -0.17361069 0.54436874 -0.077869058 -0.15485764 0.54294205 -0.10688713 -0.13137436 0.5415802 -0.13226451
		 -0.10385895 0.5401535 -0.15315033 -0.073116302 0.53879166 -0.16894585 -0.040103912 0.53742599 -0.17915612
		 -0.0058059692 0.53107834 -0.18348084 0.028713226 0.53463745 -0.18178469 0.06955719 0.55818939 -0.1963753
		 0.10585403 0.55676651 -0.18268746 0.13947296 0.55540085 -0.16278596 0.16925812 0.55403519 -0.13716203
		 0.19384384 0.5526123 -0.10625687 0.21191025 0.55124664 -0.071052946 0.22359467 0.54489899 -0.033248253
		 0.22855759 0.54846191 0.0059800893 0.22660446 0.54709625 0.04551059 0.21782303 0.54573059 0.084080867
		 0.20249176 0.54436874 0.12051565 0.18105698 0.54294205 0.15380469 0.15419769 0.53659439 0.18279496
		 -0.19636154 0.49869156 0.022240886 -0.19203949 0.50005722 0.056514248 -0.18182373 0.50141907 0.089528941
		 -0.16603088 0.49785995 0.12027097 -0.14514542 0.49922562 0.14780977 -0.11976624 0.50059128 0.17132416
		 -0.090751648 0.50201416 0.19004855 -0.058879852 0.50836182 0.20343423 -0.025211334 0.50972366 0.21109936
		 0.0093307495 0.51114655 0.21279736 0.043663025 0.51251221 0.20847264 0.076675415 0.51387787 0.19823456
		 0.10741806 0.51031876 0.182465 0.13495636 0.5116806 0.16155137 0.15841675 0.51304626 0.1362018
		 0.17713928 0.51945496 0.10715778 0.19053268 0.51583481 0.075320199 0.19822311 0.52218246 0.041595541
		 0.19989014 0.52360535 0.0070756339 0.19559479 0.52497101 -0.027197726 0.18535614 0.52633286 -0.060212411
		 0.16958618 0.52775955 -0.090954445 0.14870071 0.5291214 -0.11852106 0.12332535 0.53048706 -0.14200765
		 0.094249725 0.52692795 -0.16073389 0.062416077 0.5332756 -0.17411958 0.032604218 0.5097847 -0.2101725
		 -0.0069007874 0.51114655 -0.212143 -0.046157837 0.51251221 -0.20718803 -0.083930969 0.51387787 -0.19547254
		 -0.11911011 0.51523972 -0.17740436 -0.15061951 0.51666641 -0.15347844 -0.17749786 0.51304626 -0.12448817
		 -0.19896317 0.51945496 -0.091228791 -0.21429062 0.5208168 -0.054738387 -0.22307968 0.52218246 -0.016194066
		 -0.22499466 0.51856232 0.023336435 -0.22003937 0.52497101 0.062564783 -0.20835114 0.52135086 0.10036947
		 -0.19028091 0.52277374 0.13557154 -0.16638184 0.5291214 0.167081 -0.13734055 0.53048706 0.1939636
		 -0.1041069 0.53184891 0.21537031 -0.067642212 0.5332756 0.23072836;
	setAttr ".vt[1162:1327]" -0.02904892 0.52965546 0.23948716 0.010433197 0.53600311 0.2414317
		 0.049682617 0.53742599 0.23647673 0.087486267 0.53879166 0.22478719 0.12266541 0.5401535 0.20672087
		 -0.19518661 0.52402115 -0.16169041 -0.4454689 0.52318954 0.089636452 -0.33208466 0.13761902 -0.27406639
		 -0.33208466 0.17398071 -0.27406639 -0.2922287 0.18376541 -0.3448005 -0.2922554 0.15013504 -0.3448005
		 -0.47982788 0.13939667 -0.012497756 -0.22847366 0.52402115 0.007540917 -0.22455978 0.52407837 0.048521027
		 -0.39195251 0.52384186 0.15506336 -0.40410995 0.5237236 0.15960868 -0.42647171 0.10783768 -0.066974767
		 -0.44697952 0.11792374 -0.070396729 -0.3602562 0.094966888 -0.20250739 -0.39471817 0.097873688 -0.13686173
		 -0.4069519 0.10196686 -0.1411327 -0.36939621 0.097160339 -0.20762549 -0.45727158 0.1265831 0.0097579621
		 -0.4809494 0.14028549 0.029906003 -0.30487823 0.52407837 -0.25197381 -0.39162445 0.090755463 -0.061226398
		 -0.37402344 0.090991974 -0.12958033 -0.34484482 0.091228485 -0.19380234 -0.40717697 0.17356491 -0.14110489
		 -0.40717697 0.13708496 -0.14110489 -0.49269104 0.1477623 0.010113876 -0.30487823 0.091587067 -0.25197381
		 0.08782196 0.13921738 0.43765315 -0.42502213 0.1076622 0.085832626 -0.4454689 0.11774445 0.089636452
		 -0.39195251 0.097576141 0.15506336 -0.40410995 0.10166931 0.15960868 0.41250992 0.096389771 0.0014903881
		 -0.39715576 0.090637207 0.0091276988 -0.39028549 0.090576172 0.079344623 -0.37142563 0.090637207 0.14737044
		 -0.23857498 0.14906693 0.44071922 -0.4043808 0.13684464 0.15963462 -0.4043808 0.17338562 0.15963462
		 -0.44569397 0.18281937 0.089692064 -0.44569397 0.14888763 0.089692064 -0.25146866 0.14070129 0.41887501
		 -0.25543594 0.092060089 -0.30237079 -0.27207947 0.10843277 0.34510082 -0.28533173 0.11851501 0.36111322
		 -0.3563118 0.094493866 0.22005095 -0.31669998 0.097930908 0.28271213 -0.32649994 0.10202408 0.29111689
		 -0.36526489 0.096687317 0.22536184 -0.22108078 0.12776947 0.41000682 -0.21253967 0.14070129 0.44047451
		 0.4193306 0.10789871 -0.14893499 -0.2496376 0.09128952 0.31788826 0.40725708 0.10362625 -0.14441748
		 -0.29997635 0.090991974 0.26847744 -0.34098434 0.090755463 0.21104559 -0.32677841 0.13714218 0.2911725
		 -0.32677841 0.17362213 0.2911725 -0.36550903 0.17047882 0.22541745 -0.36550903 0.13311005 0.22541745
		 -0.13903427 0.10926437 0.42024305 -0.14596176 0.11940765 0.43981829 -0.062526703 0.099594116 0.42629358
		 -0.064605713 0.10368729 0.43905085 -0.19140625 0.091705322 0.35782844 -0.12715912 0.092121124 0.38706523
		 -0.058860779 0.092533112 0.40469408 0.26131821 0.15262604 0.43604043 0.27454376 0.1440239 0.41282448
		 -0.064876556 0.13838959 0.43910646 -0.064876556 0.17457199 0.43910646 -0.14620972 0.18382645 0.43984425
		 -0.14620972 0.15019226 0.43984425 0.23331451 0.14319229 0.43628511 0.16192245 0.11145782 0.41739574
		 0.16917801 0.12166214 0.43685976 0.011688232 0.096866608 0.42788038 0.085708618 0.10066223 0.42489588
		 0.088008881 0.10481262 0.4376272 0.01171875 0.099121094 0.43830937 0.2708168 0.095027924 0.31299073
		 0.29362488 0.1124649 0.33976212 0.24358368 0.13109207 0.4055987 0.21343994 0.094551086 0.35399866
		 0.14971542 0.094078064 0.38443667 0.081768036 0.093601227 0.40335199 0.011528015 0.093067169 0.41016996
		 0.46055222 0.12438965 -0.0789368 0.44021225 0.11406708 -0.075158931 0.34155273 0.14129639 -0.28041536
		 -0.44719696 0.18293762 -0.070341118 -0.44719696 0.14906693 -0.070341118 -0.47985458 0.16519928 -0.012716495
		 -0.47985458 0.1955719 -0.012716495 -0.44697952 0.52318954 -0.070396729 -0.42647171 0.52354431 -0.066974767
		 -0.3602562 0.37607956 -0.20250739 0.23038864 0.37607956 0.084027104 -0.4069519 0.5237236 -0.1411327
		 -0.39471817 0.52384186 -0.13686173 -0.45727158 0.52295303 0.0097579621 -0.4809494 0.52248001 0.029906003
		 -0.39162445 0.52407837 -0.061226398 -0.25149155 0.52402115 -0.037875131 -0.22108078 0.37619781 -0.12394132
		 -0.34484482 0.37619781 -0.19380234 -0.37402344 0.52407837 -0.12958033 -0.24007797 0.52402115 -0.082249388
		 0.34155273 0.17682648 -0.28041536 0.3468399 0.17641068 0.28481981 0.3468399 0.14076233 0.28481981
		 0.25318909 0.15363312 -0.42996392 -0.25146866 0.52248001 0.41887501 -0.49283218 0.20043564 0.010139829
		 -0.49283218 0.17142868 0.010139829 -0.48122406 0.16585159 0.029713219 -0.48122406 0.19610596 0.029713219
		 -0.42502213 0.52354431 0.085832626 -0.23922729 0.52248001 0.44085637 0.50728226 0.52200317 0.00066919066
		 0.25318909 0.52206421 -0.42996392 -0.24678421 0.52218246 -0.42525548 -0.49269104 0.52223969 0.010113876
		 -0.19802856 0.092475891 -0.34335089 -0.3318367 0.10268021 -0.27412015 -0.32184601 0.098587036 -0.26588038
		 0.27454376 0.52235794 0.41282448 -0.29203415 0.11934662 -0.34485611 -0.27845764 0.10920334 -0.32908839
		 -0.36961746 0.13352585 -0.20759955 0.16898346 0.18513107 0.43688944 0.16898346 0.15191269 0.43691537
		 0.23301315 0.16804886 0.43631476 0.23301315 0.19782639 0.43631476 -0.36961746 0.17077637 -0.20759955
		 0.46030807 0.18673325 -0.078908995 0.30703354 0.52307129 0.35552981 0.33717728 0.5237236 0.27655408
		 0.34708786 0.52354431 0.28476605 0.49277496 0.52235794 0.026484044 0.17851257 0.52396011 0.20502287
		 0.21059418 0.52396011 0.1723363 0.3202858 0.52390289 0.2626197 0.46030807 0.15393066 -0.078908995
		 0.011470795 0.13494873 0.43836498 0.0038604736 0.094017029 -0.39955187 -0.066410065 0.093482971 -0.39270794
		 -0.13435364 0.093009949 -0.37381858 -0.26028061 0.14088058 -0.40119424 0.46183777 0.18667221 0.081124187
		 0.46183777 0.15381241 0.081124187 0.49282837 0.16941071 0.026100324 0.49282837 0.1988945 0.026100324
		 0.46206284 0.52301407 0.081068575 0.44163895 0.52336884 0.077646613 0.37563705 0.3759613 0.21312547
		 0.21333313 0.37607956 0.12147404 0.42214966 0.52354431 0.15180638 0.41001892 0.52366638 0.14750761
		 0.47213364 0.52271652 0.00096949376 0.49291611 0.52230072 -0.023803571;
	setAttr ".vt[1328:1493]" 0.40703583 0.52390289 0.071844481 0.26690674 0.52396011 0.048521027
		 0.23648834 0.37607956 0.13455941 0.36019897 0.37607956 0.20442042 0.38941193 0.52390289 0.14019841
		 0.25548553 0.52396011 0.092867479 -0.2287178 0.12871933 -0.39486936 0.0035858154 0.10012817 -0.42766532
		 -0.072818756 0.1047554 -0.42695349 -0.070438385 0.10054398 -0.41425183 0.0036659241 0.097873688 -0.4172363
		 -0.1541481 0.12041473 -0.4261601 0.50711823 0.20464706 0.00069699623 0.50711823 0.17682648 0.00069699623
		 0.49269104 0.16976929 -0.023831377 0.49266434 0.19919205 -0.023831377 0.44021225 0.5233078 -0.075158931
		 0.46055222 0.52301407 -0.0789368 0.40725708 0.52366638 -0.14441748 0.4193306 0.52354431 -0.14893499
		 0.26493454 0.52230072 -0.41019961 0.27049255 0.52390289 0.0028324779 0.41250992 0.52390289 0.0014903881
		 0.26605606 0.52390289 -0.0427467 0.40569687 0.52390289 -0.068754338 0.25376511 0.52390289 -0.086904071
		 0.38677979 0.52390289 -0.13675237 -0.14678574 0.11027145 -0.40675169 -0.21921921 0.14123535 -0.42552984
		 -0.24678421 0.15007401 -0.42525548 0.074211121 0.094493866 -0.39402038 0.1425705 0.094966888 -0.37642118
		 0.20679474 0.09538269 -0.34718436 0.079849243 0.10582352 -0.42837715 0.077800751 0.10161209 -0.41564953
		 0.30016327 0.18631744 -0.3503876 0.30016327 0.15333557 -0.3503876 0.26477051 0.17024231 -0.41017365
		 0.26477051 0.19954681 -0.41017365 0.3003273 0.52301407 -0.35043949 0.28721619 0.52336884 -0.33442709
		 0.37161636 0.37590027 -0.20940506 -0.14240265 0.37631607 0.18766652 0.3418045 0.52354431 -0.28047097
		 0.33197403 0.52366638 -0.27206624 0.23594284 0.52277374 -0.39925155 0.22978592 0.52230072 -0.4297452
		 0.26501465 0.52390289 -0.30727202 0.17470932 0.52396011 -0.19758022 0.23399734 0.37607956 -0.12821229
		 0.35636139 0.37601852 -0.20039971 0.31538773 0.52390289 -0.25780374 0.20739365 0.52396011 -0.1654961
		 0.16104507 0.12272644 -0.42914459 0.15419769 0.11240768 -0.40959901 0.079631805 0.13999176 -0.42835119
		 0.079631805 0.1758194 -0.42835119 0.003364563 0.1724968 -0.42763937 0.003364563 0.1357193 -0.42763937
		 0.38447952 0.13714218 0.21832699 0.38447952 0.17362213 0.21832699 0.42195892 0.17688751 0.15186015
		 0.42192841 0.14129639 0.15186015 0.3067894 0.18578339 0.35558543 0.3067894 0.15268326 0.35558543
		 0.25302505 0.20393753 -0.42993796 0.25302505 0.17587662 -0.42993796 0.22954178 0.16994476 -0.42971924
		 0.22954178 0.1993103 -0.42971924 0.15419769 0.52336884 -0.40959901 0.16104507 0.52307129 -0.42914459
		 0.077800751 0.5237236 -0.41564953 0.079849243 0.52360535 -0.42837715 -0.21921921 0.52248001 -0.42552984
		 0.13690186 0.52396011 -0.22350444 0.20679474 0.52390289 -0.34718436 0.095207214 0.52396011 -0.24247351
		 0.1425705 0.52396011 -0.37642118 0.050914764 0.52396011 -0.2539165 0.074211121 0.52396011 -0.39402038
		 -0.073036194 0.17516708 -0.42692754 -0.073036194 0.13916016 -0.42692754 0.35636139 0.096271515 -0.20039971
		 0.31538773 0.096035004 -0.25780374 0.26501465 0.095798492 -0.30727202 0.22978592 0.14580154 -0.4297452
		 -0.15439606 0.18442154 -0.42613414 -0.15439606 0.15096283 -0.42613414 -0.21910858 0.16656494 -0.42550388
		 -0.21910858 0.19664001 -0.42550388 -0.1541481 0.52313232 -0.4261601 -0.14678574 0.52342606 -0.40672573
		 0.0036659241 0.37601852 -0.4172363 0.25548553 0.37607956 0.092867479 -0.072818756 0.52360535 -0.42695349
		 -0.070438385 0.52378464 -0.41425183 -0.2287178 0.522892 -0.39486936 -0.26028061 0.52248001 -0.40119424
		 -0.13435364 0.52402115 -0.37381858 -0.084537506 0.52402115 -0.24077736 0.0052032471 0.37613678 -0.25747564
		 0.0038604736 0.37613678 -0.39955187 -0.21349716 0.52402115 0.088186845 -0.10845947 0.37631607 0.21096218
		 -0.17177582 0.52396011 0.15884124 -0.14240265 0.52402115 0.18766652 -0.10845947 0.52402115 0.21096218
		 -0.070953369 0.52396011 0.22801822 -0.031097412 0.52396011 0.23831005 0.0054473877 0.37613678 -0.2308674
		 -0.22526932 0.52402115 -0.0334948 -0.066410065 0.52402115 -0.39270794 -0.040348053 0.52396011 -0.25306749
		 0.23594284 0.13204193 -0.39925155 0.38058853 0.10255814 -0.21471596 0.3418045 0.10754395 -0.28047097
		 0.33197403 0.10327148 -0.27206624 0.37161636 0.10024643 -0.20940506 0.3003273 0.12361908 -0.35043949
		 0.28721619 0.11329651 -0.33442709 0.26493454 0.14616013 -0.41019961 0.38677979 0.096450806 -0.13675237
		 0.40569687 0.096450806 -0.068754338 -0.24692154 0.2018013 -0.42522952 -0.24694824 0.17321014 -0.42522952
		 -0.26049805 0.1662674 -0.40111268 -0.26047134 0.19646072 -0.40111268 -0.27845764 0.52348709 -0.32908839
		 -0.29203415 0.52318954 -0.34485611 -0.32184601 0.52384186 -0.26588038 -0.3318367 0.5237236 -0.27412015
		 -0.47982788 0.52253723 -0.012497756 -0.12578583 0.52402115 -0.221039 -0.19802856 0.52402115 -0.34335089
		 -0.1631012 0.52402115 -0.1944048 -0.25543594 0.52402115 -0.30237079 0.049682617 0.52396011 0.23647673
		 0.090557098 0.52396011 0.22648519 0.12770081 0.52396011 0.20871733 0.1611824 0.52396011 0.18481922
		 0.19005966 0.52396011 0.15541928 -0.031097412 0.37625885 0.23831005 0.23038864 0.52396011 0.084027104
		 0.24062729 0.52396011 0.044140689 0.24388123 0.52396011 0.0031049736 0.23985672 0.52396011 -0.037875131
		 0.22885132 0.52396011 -0.077568762 -0.040348053 0.37613678 -0.25306749 0.18718719 0.52396011 -0.14819536
		 0.15778732 0.52396011 -0.17704844 0.12384415 0.52396011 -0.2003163 0.086364746 0.52396011 -0.21740015
		 0.046508789 0.52396011 -0.22766417 -0.066410065 0.37613678 -0.39270794 -0.035503387 0.52396011 -0.2268986
		 -0.075172424 0.52402115 -0.21586712 -0.11231995 0.52402115 -0.19812706 -0.14582443 0.52402115 -0.17420299
		 -0.17464828 0.52402115 -0.14479935 -0.070438385 0.37590027 -0.41425183 -0.21500015 0.52402115 -0.07337936
		 0.05575943 0.52396011 0.26368743 0.081768036 0.52396011 0.40335199 0.011528015 0.37613678 0.41016996
		 0.010185242 0.37613678 0.26809373 0.099891663 0.52396011 0.25142327;
	setAttr ".vt[1494:1659]" 0.14971542 0.52396011 0.38443667 0.1411972 0.52396011 0.23165892
		 0.21343994 0.52396011 0.35399866 0.2708168 0.52396011 0.31299073 0.29362488 0.52336884 0.33976212
		 0.24358368 0.52295303 0.4055987 0.085708618 0.52378464 0.42489588 0.088008881 0.52360535 0.4376272
		 0.38941193 0.37607956 0.14019841 0.011688232 0.37601852 0.42788038 0.16192245 0.52342606 0.41739574
		 0.16917801 0.52307129 0.43685976 0.26131821 0.52212143 0.43604043 0.16082764 0.15268326 -0.42911494
		 0.16082764 0.18572617 -0.42911494 0.30703354 0.12278748 0.35552981 0.27429962 0.19824219 0.41299132
		 0.27429962 0.16864014 0.41299132 0.26118469 0.17510605 0.43606639 0.26118469 0.20334244 0.43606639
		 0.33717728 0.10261917 0.27655408 0.34708786 0.1068306 0.28476605 0.3202858 0.095439911 0.2626197
		 0.50728226 0.15493774 0.00066919066 0.49277496 0.14503098 0.026484044 0.44163895 0.11388779 0.077646613
		 0.46206284 0.12421036 0.081068575 0.37563705 0.099712372 0.21315327 -0.058860779 0.52402115 0.40466812
		 -0.035480499 0.52402115 0.26453459 -0.12715912 0.52402115 0.38706523 -0.079849243 0.52402115 0.25309345
		 -0.19140625 0.52402115 0.35782844 -0.12151718 0.52402115 0.23412251 0.23331451 0.52241898 0.43628511
		 -0.064605713 0.52366638 0.43905085 -0.062526703 0.52378464 0.42629358 -0.14596176 0.52318954 0.43981829
		 -0.13903427 0.52348709 0.42024305 -0.21273041 0.19634247 0.44050047 -0.21273041 0.16614914 0.44053012
		 -0.23876572 0.17243576 0.44074887 -0.2387886 0.20191956 0.44077483 0.41001892 0.10327148 0.14750761
		 0.08782196 0.1752243 0.43765315 0.011470795 0.1719017 0.43836498 0.42214966 0.10754395 0.15180638
		 0.38469696 0.10202408 0.21829918 0.47213364 0.1332283 0.00096949376 0.49291611 0.14550781 -0.023803571
		 0.40703583 0.096271515 0.071844481 -0.19203949 0.52402115 0.17611417 -0.29997635 0.52407837 0.26844963
		 -0.34098434 0.37619781 0.21104559 -0.21867371 0.37619781 0.13885632 -0.15935135 0.52402115 0.20822608
		 -0.2496376 0.52407837 0.31788826 -0.21253967 0.52248001 0.44047451 -0.22108078 0.52307129 0.41000682
		 -0.31669998 0.52384186 0.28271213 -0.32649994 0.5237236 0.29111689 0.41001892 0.37584305 0.14750761
		 -0.3563118 0.37607956 0.22005095 -0.27207947 0.52348709 0.34510082 -0.28533173 0.52318954 0.36111322
		 -0.2517395 0.19628525 0.41860065 -0.2517662 0.16614914 0.41860065 -0.28557587 0.14953995 0.36114287
		 -0.28557587 0.18329239 0.36114287 0.38941193 0.096092224 0.14019841 0.36019897 0.095798492 0.20442042
		 0.38037491 0.13755798 -0.21466035 0.38037491 0.17391968 -0.21466035 0.41910553 0.17706299 -0.14890718
		 0.41910553 0.1415329 -0.14890718 -0.37142563 0.52407837 0.14737044 -0.23841095 0.52407837 0.097548112
		 -0.39028549 0.52407837 0.079344623 -0.25064468 0.52407837 0.053392589 -0.39715576 0.52407837 0.0091276988
		 -0.25507736 0.52407837 0.0077874623 -0.10774231 0.0922966 0.33209142 -0.1627388 0.091941833 0.30706626
		 -0.049274445 0.092712402 0.34718439 0.010971069 0.093128204 0.3518706 0.071098328 0.093601227 0.34603509
		 0.12926102 0.094017029 0.32984471 0.18381119 0.094432831 0.30378518 0.2329216 0.094787598 0.26868322
		 0.27526855 0.0952034 0.22556576 0.3094368 0.095439911 0.17574899 0.33443832 0.095737457 0.12077519
		 0.34952927 0.095916748 0.062262625 0.35421371 0.095973969 0.0020409413 0.34838104 0.096035004 -0.058089904
		 0.33218765 0.096035004 -0.1162966 0.30615234 0.095916748 -0.17077732 0.2710762 0.095680237 -0.21991564
		 0.22795868 0.095439911 -0.26226008 0.17811966 0.095146179 -0.29642406 0.12314606 0.094730377 -0.32145107
		 0.064632416 0.094371796 -0.33651808 0.0044136047 0.093959808 -0.34125248 -0.055740356 0.093482971 -0.33539474
		 -0.11389923 0.093067169 -0.31922477 -0.16840744 0.092655182 -0.29314297 -0.21754456 0.09223938 -0.2580651
		 -0.25986862 0.091880798 -0.21492544 -0.29408264 0.091587067 -0.16513091 -0.31905746 0.091346741 -0.11015709
		 -0.33412552 0.091171265 -0.051644534 -0.33885956 0.091053009 0.0085771456 -0.33297729 0.090991974 0.0686839
		 -0.3168335 0.091053009 0.12691468 -0.2907753 0.091171265 0.18141951 -0.25567245 0.091346741 0.23058191
		 -0.21258163 0.091644287 0.27287817 0.0076904297 0.093544006 0.0053146034 -0.44707489 0.37536621 -0.070372634
		 0.38469696 0.37584305 0.21829918 0.3202858 0.37607956 0.2626197 0.21059418 0.37607956 0.1723363
		 -0.29211426 0.37530899 -0.34483385 -0.26036453 0.37465668 -0.40115717 -0.24684906 0.37435913 -0.42524436
		 -0.21916962 0.37465668 -0.42551872 -0.15425873 0.37530899 -0.42614898 0.34708786 0.37572479 0.28476605
		 0.0034942627 0.3759613 -0.42765421 0.07975769 0.37578201 -0.42836604 0.16094589 0.37524796 -0.42913347
		 0.22967529 0.37447739 -0.42973405 0.25311279 0.37424088 -0.4299528 0.26485825 0.37447739 -0.41018847
		 0.30025864 0.37519073 -0.35041726 0.33717728 0.37584305 0.27655408 0.18718719 0.37607956 -0.14819536
		 0.21111679 0.37607956 -0.11468757 0.4604454 0.37519073 -0.078925677 0.49279785 0.37447739 -0.023816548
		 0.50720596 0.37417984 0.00068216771 0.49279785 0.37453842 0.026309794 0.46196365 0.37519073 0.081094526
		 0.42206573 0.37572479 0.15182863 -0.070953369 0.37619781 0.22801822 0.20739365 0.37607956 -0.1654961
		 0.30693054 0.37524796 0.35555208 0.27443314 0.37453842 0.41289863 0.26125717 0.37424088 0.43605155
		 0.23317719 0.37459564 0.43629995 0.16909409 0.37524796 0.4368709 0.31538773 0.37607956 -0.25780374
		 0.011615753 0.3759613 0.43833533 0.33197403 0.37584305 -0.27206624 -0.14606857 0.37530899 0.43982941
		 -0.21262741 0.37465668 0.44048563 -0.23902512 0.37465668 0.44081929 -0.25159073 0.37465668 0.41875267
		 -0.28543854 0.37536621 0.36112434 -0.32661819 0.37590027 0.29113913 0.3418045 0.37566376 -0.28047097
		 -0.4042244 0.37590027 0.15961979 -0.44556808 0.37536621 0.089662403 -0.48107147 0.37465668 0.029818879
		 -0.49275589 0.37442017 0.010126851 -0.47983932 0.3747139 -0.012597856;
	setAttr ".vt[1660:1825]" 0.049682617 0.37625885 0.23647673 0.0099105835 0.37613678 0.24148546
		 0.090557098 0.37625885 0.22648519 0.05575943 0.37613678 0.26368743 0.081768036 0.37613678 0.40335199
		 0.085708618 0.37590027 0.42489588 0.088008881 0.37578201 0.4376272 0.38058853 0.37584305 -0.21471596
		 -0.058860779 0.37613678 0.40466812 -0.035480499 0.37613678 0.26453459 -0.064605713 0.37578201 0.43905085
		 -0.062526703 0.3759613 0.42629358 -0.39195251 0.37601852 0.15506336 0.38677979 0.37601852 -0.13675237
		 -0.21349716 0.37619781 0.088186845 -0.19573212 0.37619781 0.12533532 -0.17177582 0.37613678 0.15884124
		 -0.19203949 0.37619781 0.17611417 -0.29997635 0.37619781 0.26844963 -0.31669998 0.37601852 0.28271213
		 0.25376511 0.37607956 -0.086904071 -0.36526489 0.37601852 0.22536184 -0.37142563 0.37625885 0.14737044
		 -0.23841095 0.37619781 0.097548112 -0.19518661 0.37619781 -0.16169041 -0.30487823 0.37619781 -0.25197381
		 -0.36939621 0.37601852 -0.20762549 -0.4069519 0.37584305 -0.1411327 -0.39471817 0.37601852 -0.13686173
		 -0.37402344 0.37619781 -0.12958033 -0.24007797 0.37619781 -0.082249388 -0.32184601 0.3759613 -0.26588038
		 -0.3318367 0.37584305 -0.27412015 -0.17464828 0.37619781 -0.14479935 -0.19797516 0.37619781 -0.11082813
		 -0.21500015 0.37619781 -0.07337936 0.077800751 0.37590027 -0.41564953 0.4193306 0.37566376 -0.14893499
		 0.050914764 0.37613678 -0.2539165 0.074211121 0.37607956 -0.39402038 0.40725708 0.37578201 -0.14441748
		 -0.072818756 0.37578201 -0.42695349 -0.22455978 0.37637711 0.048521027 0.12770081 0.37625885 0.20871733
		 -0.22847366 0.37631607 0.007540917 -0.22526932 0.37631607 -0.0334948 0.19005966 0.37625885 0.15541928
		 0.1611824 0.37625885 0.18481922 0.24062729 0.37619781 0.044140689 0.24388123 0.37619781 0.0031049736
		 0.23985672 0.37619781 -0.037875131 0.22885132 0.37619781 -0.077568762 -0.14582443 0.37631607 -0.17420299
		 0.15778732 0.37625885 -0.17704844 -0.11231995 0.37631607 -0.19812706 -0.075172424 0.37625885 -0.21586712
		 -0.035503387 0.37625885 -0.2268986 0.086364746 0.37625885 -0.21740015 0.046508789 0.37625885 -0.22766417
		 0.12384415 0.37625885 -0.2003163 -0.12844467 0.37631607 0.17070687 -0.09765625 0.37631607 0.19183739
		 -0.06363678 0.37619781 0.20730479 -0.027488708 0.37625885 0.21664196 0.0097007751 0.37613678 0.21952079
		 0.045780182 0.37625885 0.21497732 0.08285141 0.37625885 0.20591451 0.11654282 0.37625885 0.18980201
		 0.14691162 0.37625885 0.16812651 0.17310333 0.37625885 0.14145894 0.19421005 0.37607956 0.11067057
		 0.20967865 0.37607956 0.076704927 0.21896362 0.37619781 0.040529653 0.22192001 0.37619781 0.0033107363
		 0.21826935 0.37619781 -0.033858128 0.20828629 0.37619781 -0.06986101 0.19219589 0.37607956 -0.1035282
		 0.17049789 0.37607956 -0.13391988 0.14383316 0.37625885 -0.16008879 0.11304474 0.37625885 -0.18119337
		 0.079048157 0.37625885 -0.19668671 0.042900085 0.37625885 -0.20599794 0.005657196 0.37613678 -0.20890272
		 -0.031486511 0.37625885 -0.20530279 -0.067466736 0.37625885 -0.19529644 -0.10115814 0.37625885 -0.17920803
		 -0.13154602 0.37631607 -0.15750843 -0.15769196 0.37619781 -0.13084085 -0.17884827 0.37619781 -0.10002838
		 -0.19429016 0.37619781 -0.066060886 -0.20360565 0.37631607 -0.029885614 -0.20650864 0.37631607 0.007333301
		 -0.20296097 0.37637711 0.044502169 -0.19292831 0.37619781 0.080479093 -0.17681503 0.37619781 0.11417224
		 -0.15508652 0.37613678 0.14456207 -0.14582443 0.50254822 -0.17420299 -0.17464828 0.50254822 -0.14479935
		 -0.19518661 0.50254822 -0.16169041 -0.30487823 0.50254822 -0.25197381 -0.32184601 0.50236893 -0.26588038
		 -0.3318367 0.50218964 -0.27412015 -0.29204941 0.50165558 -0.34485239 -0.26029205 0.50100327 -0.40118682
		 -0.24679565 0.50070953 -0.42525548 -0.21921158 0.50100327 -0.42552984 -0.15416718 0.50165558 -0.4261601
		 -0.072818756 0.50213242 -0.42695349 -0.070438385 0.50231171 -0.41425183 -0.066410065 0.50248718 -0.39270794
		 -0.040348053 0.50248718 -0.25306749 -0.035503387 0.50248718 -0.2268986 -0.075172424 0.50248718 -0.21586712
		 -0.11231995 0.50254822 -0.19812706 0.20739365 0.50236893 -0.1654961 0.31538773 0.50236893 -0.25780374
		 0.33197403 0.50213242 -0.27206624 0.3418045 0.50201416 -0.28047097 0.30031586 0.5014801 -0.35043949
		 0.26491928 0.50076675 -0.41019961 0.25318146 0.50053024 -0.42996392 0.22977066 0.50076675 -0.4297452
		 0.16102982 0.50153732 -0.42914087 0.079833984 0.50207138 -0.42837715 0.077800751 0.50218964 -0.41564953
		 0.074211121 0.50242996 -0.39402038 0.050914764 0.50242996 -0.2539165 0.046508789 0.50254822 -0.22766417
		 0.086364746 0.50254822 -0.21740015 0.12384415 0.50254822 -0.2003163 0.15778732 0.50254822 -0.17704844
		 0.18718719 0.50236893 -0.14819536 -0.23841095 0.5010643 0.097548112 -0.37142563 0.50112534 0.14737044
		 -0.39195251 0.50088501 0.15506336 -0.40412903 0.50076675 0.15961052 -0.44548416 0.5002327 0.089640163
		 -0.48096848 0.49952316 0.029891176 -0.49270248 0.49928284 0.01011573 -0.4798317 0.49958038 -0.012512585
		 -0.44699478 0.5002327 -0.070393026 -0.4069519 0.50076675 -0.1411327 -0.39471817 0.50088501 -0.13686173
		 -0.37402344 0.50112534 -0.12958033 -0.24007797 0.5010643 -0.082249388 -0.21500015 0.5010643 -0.07337936
		 -0.22526932 0.5010643 -0.0334948 -0.22847366 0.5010643 0.007540917 -0.22455978 0.50112534 0.048521027
		 -0.21349716 0.5010643 0.088186845 -0.058860779 0.49264145 0.40466812 -0.062526703 0.49240494 0.42629358
		 -0.064605713 0.49228668 0.43905085 -0.14598465 0.49175262 0.43981829 -0.21256256 0.49110031 0.44047824
		 -0.23918533 0.49110031 0.44084898 -0.25149536 0.49110031 0.41884905 -0.28535461 0.49180984 0.36111692
		 -0.32652664 0.4923439 0.29112244 -0.31669998 0.49246216 0.28271213 -0.29997635 0.49269867 0.26844963
		 -0.19203949 0.49264145 0.17611417 -0.17177582 0.49258041 0.15884124 -0.14240265 0.49264145 0.18766652
		 -0.10845947 0.49264145 0.21096218 -0.070953369 0.49258041 0.22801822;
	setAttr ".vt[1826:1991]" -0.031097412 0.49258041 0.23831005 -0.035480499 0.49264145 0.26453459
		 0.3202858 0.49785995 0.2626197 0.21059418 0.49785995 0.1723363 0.19005966 0.49803925 0.15541928
		 0.1611824 0.49803925 0.18481922 0.12770081 0.49803925 0.20871733 0.090557098 0.49803925 0.22648519
		 0.049682617 0.49803925 0.23647673 0.05575943 0.49792099 0.26368743 0.081768036 0.49792099 0.40335199
		 0.085708618 0.49768448 0.42489588 0.088008881 0.49756622 0.4376272 0.16916275 0.49703217 0.43686348
		 0.23329544 0.49631882 0.43628883 0.26130676 0.49602127 0.43604043 0.27452469 0.49631882 0.41283932
		 0.30701828 0.49697113 0.35553354 0.34708786 0.49750519 0.28476605 0.33717728 0.49762344 0.27655408
		 0.46205139 0.5048027 0.081072286 0.49277878 0.50415039 0.026461801 0.50727463 0.50379181 0.00067104399
		 0.49290085 0.50415039 -0.023805425 0.46054077 0.5048027 -0.078934945 0.4193306 0.50533676 -0.14893499
		 0.40725708 0.50545502 -0.14441748 0.38677979 0.50569153 -0.13675237 0.25376511 0.50569153 -0.086904071
		 0.22885132 0.50587082 -0.077568762 0.23985672 0.50587082 -0.037875131 0.24388123 0.50587082 0.0031049736
		 0.24062729 0.50587082 0.044140689 0.23038864 0.50569153 0.084027104 0.25548553 0.50569153 0.092867479
		 0.38941193 0.50569153 0.14019841 0.41001892 0.50545502 0.14750761 0.42213821 0.50533676 0.15180823
		 -0.24007797 0.40093231 -0.082249388 -0.21500015 0.40093231 -0.07337936 -0.22526932 0.40093231 -0.0334948
		 -0.22847366 0.40093231 0.007540917 -0.22455978 0.40093231 0.048521027 -0.21349716 0.40093231 0.088186845
		 -0.23841095 0.40093231 0.097548112 -0.37142563 0.40093231 0.14737044 -0.39195251 0.40075684 0.15506336
		 -0.40420532 0.40057755 0.15961795 -0.44555283 0.40010452 0.0896587 -0.4810524 0.39939117 0.02983371
		 -0.49274826 0.39915466 0.010123145 -0.47983932 0.39939117 -0.012581173 -0.44705582 0.40010452 -0.070376337
		 -0.4069519 0.40057755 -0.1411327 -0.39471817 0.4006958 -0.13686173 -0.37402344 0.40093231 -0.12958033
		 -0.062526703 0.39630508 0.42629358 -0.058860779 0.39648438 0.40466812 -0.035480499 0.39648438 0.26453459
		 -0.031097412 0.39660263 0.23831005 -0.070953369 0.39654541 0.22801822 -0.10845947 0.39666367 0.21096218
		 -0.14240265 0.39666367 0.18766652 -0.17177582 0.39648438 0.15884124 -0.19203949 0.39654541 0.17611417
		 -0.29997635 0.39654541 0.26844963 -0.31669998 0.39630508 0.28271213 -0.32659912 0.39624786 0.29113728
		 -0.28542328 0.39571381 0.36112434 -0.25157166 0.39500046 0.41876748 -0.23905563 0.39500046 0.44082302
		 -0.21261215 0.39500046 0.44048563 -0.14605331 0.39565277 0.43982571 -0.064605713 0.39612961 0.43905085
		 -0.040348053 0.40081406 -0.25306749 -0.066410065 0.40081406 -0.39270794 -0.070438385 0.40057755 -0.41425183
		 -0.072818756 0.40039825 -0.42695349 -0.15423965 0.39992523 -0.42614898 -0.21917725 0.39927292 -0.42551872
		 -0.24683762 0.39897537 -0.42524806 -0.26035309 0.39927292 -0.40116459 -0.29210663 0.39998627 -0.34483758
		 -0.3318367 0.40052032 -0.27412015 -0.32184601 0.40063858 -0.26588038 -0.30487823 0.40087509 -0.25197381
		 -0.19518661 0.40081406 -0.16169041 -0.17464828 0.40081406 -0.14479935 -0.14582443 0.40093231 -0.17420299
		 -0.11231995 0.40093231 -0.19812706 -0.075172424 0.40093231 -0.21586712 -0.035503387 0.40093231 -0.2268986
		 0.20739365 0.40206146 -0.1654961 0.18718719 0.40206146 -0.14819536 0.15778732 0.40217972 -0.17704844
		 0.12384415 0.40217972 -0.2003163 0.086364746 0.40217972 -0.21740015 0.046508789 0.40224075 -0.22766417
		 0.050914764 0.40206146 -0.2539165 0.074211121 0.40206146 -0.39402038 0.077800751 0.40182495 -0.41564953
		 0.079772949 0.4017067 -0.42836604 0.16096497 0.40117264 -0.42913347 0.22969055 0.40045929 -0.42973405
		 0.25312805 0.40022278 -0.4299528 0.26486969 0.40045929 -0.41018847 0.30027008 0.40117264 -0.35042095
		 0.3418045 0.40164566 -0.28047097 0.33197403 0.40176392 -0.27206624 0.31538773 0.40200043 -0.25780374
		 0.25548553 0.40146637 0.092867479 0.23038864 0.40146637 0.084027104 0.24062729 0.40158463 0.044140689
		 0.24388123 0.40158463 0.0031049736 0.23985672 0.40158463 -0.037875131 0.22885132 0.40158463 -0.077568762
		 0.25376511 0.40146637 -0.086904071 0.38677979 0.40140915 -0.13675237 0.40725708 0.40117264 -0.14441748
		 0.4193306 0.40105438 -0.14893499 0.46046448 0.40052032 -0.078925677 0.49281693 0.39986801 -0.023814693
		 0.50721741 0.39957047 0.00068031438 0.49279404 0.39986801 0.026339455 0.46197891 0.40052032 0.081088968
		 0.42208099 0.40105438 0.15182492 0.41001892 0.40117264 0.14750761 0.38941193 0.40140915 0.14019841
		 0.05575943 0.40087509 0.26368743 0.049682617 0.40099335 0.23647673 0.090557098 0.40099335 0.22648519
		 0.12770081 0.40099335 0.20871733 0.1611824 0.40099335 0.18481922 0.19005966 0.40099335 0.15541928
		 0.21059418 0.40081406 0.1723363 0.3202858 0.40081406 0.2626197 0.33717728 0.40057755 0.27655408
		 0.34708786 0.40045929 0.28476605 0.3069458 0.39998627 0.35554835 0.27444839 0.39927292 0.41288751
		 0.2612648 0.39903641 0.43605155 0.23320007 0.39933395 0.43629622 0.16910553 0.39998627 0.4368709
		 0.088008881 0.40052032 0.4376272 0.085708618 0.40063858 0.42489588 0.081768036 0.40087509 0.40335199
		 0.079738617 0.34897232 -0.42836231 0.16093063 0.34843826 -0.42912975 0.2296524 0.34772491 -0.42973036
		 0.25309753 0.3474884 -0.4299491 0.26484299 0.34772491 -0.41018477 0.30024338 0.34843826 -0.35041353
		 0.34177017 0.34891129 -0.28046355 0.38056183 0.34909058 -0.21470855 0.41930008 0.34891129 -0.14893128
		 0.46042633 0.34837723 -0.078921966 0.49278259 0.34772491 -0.0238184 0.5071907 0.34742737 0.00068402104
		 0.49280167 0.34772491 0.026276426 0.46194458 0.34843826 0.081098236 0.42205048 0.34897232 0.15183419
		 0.38467026 0.34909058 0.21830289 0.34705353 0.34897232 0.28477347 0.30690765 0.34843826 0.35555947
		 0.27441025 0.34778595 0.41291347 0.26124954 0.3474884 0.43605524;
	setAttr ".vt[1992:2044]" 0.2331543 0.34778595 0.43629995 0.16907883 0.34849548 0.4368746
		 0.087982178 0.34902954 0.43763092 0.01159668 0.34920883 0.43833902 -0.06464386 0.34902954 0.43905827
		 -0.14608765 0.34855652 0.43982941 -0.21264267 0.34790421 0.44048935 -0.23898697 0.34790421 0.4408119
		 -0.25161362 0.34790421 0.41873041 -0.28545761 0.34861374 0.36112803 -0.32663727 0.3491478 0.2911447
		 -0.36529541 0.34926605 0.22536926 -0.40424347 0.3491478 0.15962166 -0.44558334 0.34861374 0.089666113
		 -0.48109818 0.34790421 0.029802198 -0.49277115 0.34766388 0.010128705 -0.47984314 0.34790421 -0.01261454
		 -0.44709015 0.34861374 -0.070368923 -0.40698242 0.34909058 -0.14112899 -0.36942673 0.34926605 -0.2076218
		 -0.33187103 0.34909058 -0.27411273 -0.29213333 0.34855652 -0.34483016 -0.26038361 0.34790421 -0.40114975
		 -0.2468605 0.34760666 -0.42524067 -0.21916199 0.34784317 -0.425515 -0.1542778 0.34855652 -0.42614526
		 -0.072849274 0.34902954 -0.42694977 0.0034790039 0.34920883 -0.42765048 0.25160217 -3.8146973e-06 0.36181045
		 0.011615753 -3.8146973e-06 0.43814671 -0.23154831 -3.8146973e-06 0.37260672 -0.40068436 -3.8146973e-06 0.1860005
		 -0.44210052 -3.8146973e-06 -0.06240698 -0.34264755 -3.8146973e-06 -0.29379016 -0.13386536 -3.8146973e-06 -0.43465939
		 0.11792374 -3.8146973e-06 -0.44025621 0.33277512 -3.8146973e-06 -0.30888823 0.4425087 -3.8146973e-06 -0.082184277
		 0.4122467 -3.8146973e-06 0.16783407 0.0013237 0 -0.0070887851 -0.218721 0.093544006 0.35122114
		 0.011164716 0.093544006 0.41319105 0.23805098 0.093544006 0.3410247 0.38990176 0.093544006 0.15764245
		 0.41852498 0.093544006 -0.078724086 0.31480041 0.093544006 -0.29304799 0.11166905 0.093544006 -0.4172729
		 -0.1263514 0.093544006 -0.41195205 -0.32374096 0.093544006 -0.27878481 -0.41778493 0.093544006 -0.060038611
		 -0.37864062 0.093544006 0.17481434 0.0014351851 0.093544006 -0.0077598016 0.0017718298 0.52212143 0.014650007;
	setAttr -s 4091 ".ed";
	setAttr ".ed[0:165]"  30 29 0 29 28 0 28 27 0 27 26 0 26 25 0 25 24 0 24 23 0
		 23 22 0 22 21 0 21 20 0 20 30 0 41 40 0 40 39 0 39 38 0 38 37 0 37 36 0 36 35 0 35 34 0
		 34 33 0 33 32 0 32 31 0 31 41 0 396 432 1 432 431 1 431 360 1 360 361 0 361 396 1
		 145 144 0 144 143 0 143 142 0 142 141 0 141 140 0 140 139 0 139 138 0 138 152 0 152 151 0
		 151 150 0 150 149 0 149 173 0 173 172 0 172 155 0 155 156 0 156 157 0 157 158 0 158 159 0
		 159 160 0 160 161 0 161 162 0 162 164 0 164 163 0 163 154 0 154 153 0 153 167 0 167 168 0
		 168 169 0 169 171 0 171 170 0 170 166 0 166 165 0 165 148 0 148 147 0 147 146 0 146 145 0
		 393 427 1 427 426 1 426 392 1 392 355 0 355 393 1 1030 1065 1 1065 1064 1 1064 1024 1
		 1024 1025 1 1025 1030 1 1049 1088 1 1088 1087 1 1087 1042 1 1042 1043 1 1043 1049 1
		 3 2 1 2 1 1 1 0 1 0 3 1 7 6 1 6 5 1 5 4 1 4 7 1 11 10 1 10 9 1 9 8 1 8 11 1 15 14 1
		 14 13 1 13 12 1 12 15 1 19 18 1 18 17 1 17 16 1 16 19 1 1 6 1 7 0 1 43 42 1 42 2 1
		 3 43 1 5 10 1 11 4 1 9 14 1 15 8 1 13 18 1 19 12 1 17 42 1 43 16 1 7 45 1 45 44 1
		 44 0 1 45 28 1 29 44 1 2 47 1 47 46 1 46 1 1 47 39 1 40 46 1 11 49 1 49 48 1 48 4 1
		 49 26 1 27 48 1 6 51 1 51 50 1 50 5 1 51 41 1 31 50 1 15 53 1 53 52 1 52 8 1 53 24 1
		 25 52 1 10 55 1 55 54 1 54 9 1 55 32 1 33 54 1 19 57 1 57 56 1 56 12 1 57 22 1 23 56 1
		 14 59 1 59 58 1 58 13 1 59 34 1 35 58 1 43 61 1 61 60 1 60 16 1 61 20 1 21 60 1 18 63 1
		 63 62 1 62 17 1 63 36 1 37 62 1 3 64 1 64 61 1 64 30 1 42 65 1 65 47 1;
	setAttr ".ed[166:331]" 65 38 1 44 64 1 46 51 1 48 45 1 50 55 1 52 49 1 54 59 1
		 56 53 1 58 63 1 60 57 1 62 65 1 374 373 0 387 386 0 373 372 0 386 385 0 362 361 0
		 372 371 0 385 384 0 371 370 0 384 383 0 360 359 0 370 369 0 383 382 0 359 358 0 369 368 0
		 382 381 0 358 357 0 368 367 0 381 380 0 357 356 0 367 366 0 380 379 0 356 355 0 366 365 0
		 379 378 0 392 391 0 365 364 0 378 377 0 391 390 0 364 363 0 377 376 0 390 389 0 363 362 0
		 376 375 0 389 388 0 183 100 1 100 101 1 101 185 1 185 183 1 225 98 1 98 99 1 99 226 1
		 226 225 1 208 96 1 96 97 1 97 243 1 243 208 1 199 94 1 94 95 1 95 201 1 201 199 1
		 236 92 1 92 93 1 93 234 1 234 236 1 191 90 1 90 91 1 91 193 1 193 191 1 207 89 1
		 89 98 1 225 207 1 202 87 1 87 88 1 88 175 1 175 202 1 216 85 1 85 86 1 86 214 1 214 216 1
		 181 84 1 84 100 1 183 181 1 197 83 1 83 94 1 199 197 1 97 82 1 82 244 1 244 243 1
		 99 81 1 81 222 1 222 226 1 189 80 1 80 90 1 191 189 1 93 79 1 79 232 1 232 234 1
		 205 78 1 78 89 1 207 205 1 86 77 1 77 212 1 212 214 1 179 76 1 76 84 1 181 179 1
		 81 75 1 75 220 1 220 222 1 187 74 1 74 80 1 189 187 1 229 72 1 72 73 1 73 230 1 230 229 1
		 82 83 1 197 244 1 77 71 1 71 210 1 210 212 1 195 70 1 70 72 1 229 195 1 177 69 1
		 69 76 1 179 177 1 79 78 1 205 232 1 241 67 1 67 68 1 68 238 1 238 241 1 75 66 1 66 218 1
		 218 220 1 101 74 1 187 185 1 73 67 1 241 230 1 95 87 1 202 201 1 71 96 1 208 210 1
		 91 70 1 195 193 1 68 92 1 236 238 1 88 69 1 177 175 1 66 85 1 216 218 1 1106 1070 1
		 1070 1071 1 1071 1107 1 1107 1106 1 275 122 1 122 135 1 135 274 1 274 275 1 247 118 1
		 118 117 1 117 248 1 248 247 1 272 127 1;
	setAttr ".ed[332:497]" 127 134 1 134 269 1 269 272 1 267 105 1 105 104 1 104 268 1
		 268 267 1 104 119 1 119 249 1 249 268 1 252 131 1 131 130 1 130 250 1 250 252 1 256 112 1
		 112 133 1 133 262 1 262 256 1 253 115 1 115 114 1 114 254 1 254 253 1 130 116 1 116 251 1
		 251 250 1 114 113 1 113 255 1 255 254 1 261 110 1 110 109 1 109 263 1 263 261 1 113 112 1
		 256 255 1 134 103 1 103 270 1 270 269 1 276 123 1 123 122 1 275 276 1 258 132 1 132 120 1
		 120 257 1 257 258 1 120 131 1 252 257 1 277 136 1 136 123 1 276 277 1 116 115 1 253 251 1
		 103 102 1 102 271 1 271 270 1 278 124 1 124 136 1 277 278 1 260 111 1 111 110 1 261 260 1
		 117 127 1 272 248 1 279 125 1 125 124 1 278 279 1 133 121 1 121 259 1 259 262 1 273 129 1
		 129 132 1 258 273 1 280 137 1 137 125 1 279 280 1 109 108 1 108 264 1 264 263 1 119 128 1
		 128 246 1 246 249 1 281 126 1 126 137 1 280 281 1 108 107 1 107 265 1 265 264 1 121 111 1
		 260 259 1 102 126 1 281 271 1 107 106 1 106 266 1 266 265 1 135 129 1 273 274 1 106 105 1
		 267 266 1 128 118 1 247 246 1 66 160 1 159 85 1 88 138 1 139 69 1 68 171 1 169 92 1
		 91 147 1 148 70 1 71 156 1 155 96 1 95 151 1 152 87 1 73 166 1 170 67 1 101 143 1
		 144 74 1 75 161 1 79 167 1 153 78 1 140 76 1 165 72 1 77 157 1 82 173 1 149 83 1
		 145 80 1 81 162 1 141 84 1 86 158 1 154 89 1 93 168 1 146 90 1 99 164 1 97 172 1
		 150 94 1 142 100 1 163 98 1 289 275 1 274 290 1 290 289 1 317 247 1 248 293 1 293 317 1
		 294 272 1 269 295 1 295 294 1 301 267 1 268 300 1 300 301 1 249 299 1 299 300 1 310 252 1
		 250 315 1 315 310 1 297 256 1 262 298 1 298 297 1 313 253 1 254 312 1 312 313 1 251 314 1
		 314 315 1 255 311 1 311 312 1 306 261 1 263 305 1 305 306 1 297 311 1;
	setAttr ".ed[498:663]" 270 296 1 296 295 1 288 276 1 289 288 1 292 258 1 257 309 1
		 309 292 1 310 309 1 287 277 1 288 287 1 313 314 1 271 282 1 282 296 1 286 278 1 287 286 1
		 308 260 1 306 308 1 294 293 1 285 279 1 286 285 1 259 307 1 307 298 1 291 273 1 292 291 1
		 284 280 1 285 284 1 264 304 1 304 305 1 246 316 1 316 299 1 283 281 1 284 283 1 265 303 1
		 303 304 1 308 307 1 283 282 1 266 302 1 302 303 1 291 290 1 301 302 1 128 242 1 242 245 1
		 245 118 1 203 202 1 175 174 1 174 203 1 177 176 1 176 174 1 179 178 1 178 176 1 181 180 1
		 180 178 1 183 182 1 182 180 1 185 184 1 184 182 1 187 186 1 186 184 1 189 188 1 188 186 1
		 191 190 1 190 188 1 193 192 1 192 190 1 195 194 1 194 192 1 229 228 1 228 194 1 245 244 1
		 197 196 1 196 245 1 199 198 1 198 196 1 201 200 1 200 198 1 203 200 1 233 232 1 205 204 1
		 204 233 1 207 206 1 206 204 1 225 224 1 224 206 1 243 242 1 242 209 1 209 208 1 209 211 1
		 211 210 1 211 213 1 213 212 1 213 215 1 215 214 1 215 217 1 217 216 1 217 219 1 219 218 1
		 219 221 1 221 220 1 221 223 1 223 222 1 223 227 1 227 226 1 227 224 1 241 240 1 240 231 1
		 231 230 1 231 228 1 233 235 1 235 234 1 235 237 1 237 236 1 237 239 1 239 238 1 239 240 1
		 106 215 1 213 105 1 317 316 1 135 190 1 192 129 1 107 217 1 102 174 1 176 126 1 121 224 1
		 227 111 1 108 219 1 178 137 1 119 209 1 109 221 1 180 125 1 194 132 1 133 206 1 182 124 1
		 117 196 1 198 127 1 223 110 1 184 136 1 103 203 1 116 239 1 237 115 1 186 123 1 120 228 1
		 231 131 1 188 122 1 134 200 1 113 233 1 204 112 1 114 235 1 130 240 1 104 211 1 346 316 1
		 317 347 1 347 346 1 334 298 1 307 335 1 335 334 1 341 302 1 301 342 1 342 341 1 322 286 1
		 287 323 1 323 322 1 340 303 1 341 340 1 375 374 0 388 387 0 288 324 1;
	setAttr ".ed[664:829]" 324 323 1 339 304 1 340 339 1 289 325 1 325 324 1 338 305 1
		 339 338 1 290 326 1 326 325 1 337 306 1 338 337 1 291 327 1 327 326 1 336 308 1 337 336 1
		 292 328 1 328 327 1 336 335 1 309 352 1 352 328 1 293 329 1 329 347 1 353 310 1 315 354 1
		 354 353 1 294 330 1 330 329 1 353 352 1 332 296 1 282 318 1 318 332 1 295 331 1 331 330 1
		 350 312 1 311 351 1 351 350 1 283 319 1 319 318 1 349 313 1 350 349 1 332 331 1 345 299 1
		 346 345 1 284 320 1 320 319 1 348 314 1 349 348 1 297 333 1 333 351 1 344 300 1 345 344 1
		 285 321 1 321 320 1 348 354 1 334 333 1 344 342 1 1043 346 1 347 1044 1 1044 1043 1
		 1027 330 1 331 1028 1 1028 1027 1 1021 324 1 325 1022 1 1022 1021 1 1037 339 1 340 1038 1
		 1038 1037 1 1029 332 1 318 1015 1 1015 1029 1 1048 351 1 333 1031 1 1031 1048 1 319 1016 1
		 1016 1015 1 1029 1028 1 334 1032 1 1032 1031 1 326 1023 1 1023 1022 1 341 1039 1
		 1039 1038 1 320 1017 1 1017 1016 1 335 1033 1 1033 1032 1 327 1024 1 1024 1023 1
		 342 1040 1 1040 1039 1 321 1018 1 1018 1017 1 336 1034 1 1034 1033 1 328 1025 1 1068 354 1
		 348 1045 1 1045 1068 1 349 1046 1 1046 1045 1 362 396 1 356 393 1 357 394 1 394 393 1
		 358 395 1 395 394 1 363 397 1 397 396 1 364 398 1 398 397 1 365 399 1 399 398 1 366 400 1
		 400 399 1 367 401 1 401 400 1 368 402 1 402 401 1 369 403 1 403 402 1 370 404 1 404 403 1
		 371 405 1 405 404 1 372 406 1 406 405 1 373 407 1 407 406 1 374 408 1 408 407 1 375 409 1
		 409 408 1 376 410 1 410 409 1 377 411 1 411 410 1 378 412 1 412 411 1 379 413 1 413 412 1
		 380 414 1 414 413 1 381 415 1 415 414 1 382 416 1 416 415 1 383 417 1 417 416 1 384 418 1
		 418 417 1 385 419 1 419 418 1 386 420 1 420 419 1 387 421 1 421 420 1 388 422 1 422 421 1
		 389 423 1 423 422 1 390 424 1 424 423 1 391 425 1 425 424 1 426 425 1;
	setAttr ".ed[830:995]" 394 428 1 428 427 1 395 429 1 429 428 1 430 466 1 466 429 1
		 395 430 1 359 430 1 431 430 1 397 433 1 433 432 1 398 434 1 434 433 1 399 435 1 435 434 1
		 400 436 1 436 435 1 401 437 1 437 436 1 402 438 1 438 437 1 403 439 1 439 438 1 404 440 1
		 440 439 1 405 441 1 441 440 1 406 442 1 442 441 1 407 443 1 443 442 1 408 444 1 444 443 1
		 409 445 1 445 444 1 410 446 1 446 445 1 411 447 1 447 446 1 412 448 1 448 447 1 413 449 1
		 449 448 1 414 450 1 450 449 1 415 451 1 451 450 1 416 452 1 452 451 1 417 453 1 453 452 1
		 418 454 1 454 453 1 419 455 1 455 454 1 420 456 1 456 455 1 421 457 1 457 456 1 422 458 1
		 458 457 1 423 459 1 459 458 1 424 460 1 460 459 1 425 461 1 461 460 1 426 462 1 462 461 1
		 427 463 1 463 462 1 428 464 1 464 463 1 429 465 1 465 464 1 431 467 1 467 466 1 432 468 1
		 468 467 1 433 469 1 469 468 1 434 470 1 470 469 1 435 471 1 471 470 1 436 472 1 472 471 1
		 437 473 1 473 472 1 438 474 1 474 473 1 439 475 1 475 474 1 440 476 1 476 475 1 441 477 1
		 477 476 1 442 478 1 478 477 1 443 479 1 479 478 1 444 480 1 480 479 1 445 481 1 481 480 1
		 446 482 1 482 481 1 447 483 1 483 482 1 448 484 1 484 483 1 449 485 1 485 484 1 450 486 1
		 486 485 1 451 487 1 487 486 1 452 488 1 488 487 1 453 489 1 489 488 1 454 490 1 490 489 1
		 455 491 1 491 490 1 456 492 1 492 491 1 457 493 1 493 492 1 458 494 1 494 493 1 459 495 1
		 495 494 1 460 496 1 496 495 1 461 497 1 497 496 1 462 498 1 498 497 1 463 499 1 499 498 1
		 464 500 1 500 499 1 465 501 1 501 500 1 502 538 1 538 501 1 465 502 1 466 502 1 467 503 1
		 503 502 1 468 504 1 504 503 1 469 505 1 505 504 1 470 506 1 506 505 1 471 507 1 507 506 1
		 472 508 1 508 507 1 473 509 1 509 508 1 474 510 1 510 509 1 475 511 1;
	setAttr ".ed[996:1161]" 511 510 1 476 512 1 512 511 1 477 513 1 513 512 1 478 514 1
		 514 513 1 479 515 1 515 514 1 480 516 1 516 515 1 481 517 1 517 516 1 482 518 1 518 517 1
		 483 519 1 519 518 1 484 520 1 520 519 1 485 521 1 521 520 1 486 522 1 522 521 1 487 523 1
		 523 522 1 488 524 1 524 523 1 489 525 1 525 524 1 490 526 1 526 525 1 491 527 1 527 526 1
		 492 528 1 528 527 1 493 529 1 529 528 1 494 530 1 530 529 1 495 531 1 531 530 1 496 532 1
		 532 531 1 497 533 1 533 532 1 498 534 1 534 533 1 499 535 1 535 534 1 500 536 1 536 535 1
		 501 537 1 537 536 1 503 539 1 539 538 1 504 540 1 540 539 1 505 541 1 541 540 1 506 542 1
		 542 541 1 507 543 1 543 542 1 508 544 1 544 543 1 509 545 1 545 544 1 510 546 1 546 545 1
		 511 547 1 547 546 1 512 548 1 548 547 1 513 549 1 549 548 1 514 550 1 550 549 1 515 551 1
		 551 550 1 516 552 1 552 551 1 517 553 1 553 552 1 518 554 1 554 553 1 519 555 1 555 554 1
		 520 556 1 556 555 1 521 557 1 557 556 1 522 558 1 558 557 1 523 559 1 559 558 1 524 560 1
		 560 559 1 525 561 1 561 560 1 526 562 1 562 561 1 527 563 1 563 562 1 528 564 1 564 563 1
		 529 565 1 565 564 1 530 566 1 566 565 1 531 567 1 567 566 1 532 568 1 568 567 1 533 569 1
		 569 568 1 534 570 1 570 569 1 535 571 1 571 570 1 536 572 1 572 571 1 537 573 1 573 572 1
		 574 610 1 610 573 1 537 574 1 538 574 1 539 575 1 575 574 1 540 576 1 576 575 1 541 577 1
		 577 576 1 542 578 1 578 577 1 543 579 1 579 578 1 544 580 1 580 579 1 545 581 1 581 580 1
		 546 582 1 582 581 1 547 583 1 583 582 1 548 584 1 584 583 1 549 585 1 585 584 1 550 586 1
		 586 585 1 551 587 1 587 586 1 552 588 1 588 587 1 553 589 1 589 588 1 554 590 1 590 589 1
		 555 591 1 591 590 1 556 592 1 592 591 1 557 593 1 593 592 1 558 594 1;
	setAttr ".ed[1162:1327]" 594 593 1 559 595 1 595 594 1 560 596 1 596 595 1 561 597 1
		 597 596 1 562 598 1 598 597 1 563 599 1 599 598 1 564 600 1 600 599 1 565 601 1 601 600 1
		 566 602 1 602 601 1 567 603 1 603 602 1 568 604 1 604 603 1 569 605 1 605 604 1 570 606 1
		 606 605 1 571 607 1 607 606 1 572 608 1 608 607 1 573 609 1 609 608 1 575 611 1 611 610 1
		 576 612 1 612 611 1 577 613 1 613 612 1 578 614 1 614 613 1 579 615 1 615 614 1 580 616 1
		 616 615 1 581 617 1 617 616 1 582 618 1 618 617 1 583 619 1 619 618 1 584 620 1 620 619 1
		 585 621 1 621 620 1 586 622 1 622 621 1 587 623 1 623 622 1 588 624 1 624 623 1 589 625 1
		 625 624 1 590 626 1 626 625 1 591 627 1 627 626 1 592 628 1 628 627 1 593 629 1 629 628 1
		 594 630 1 630 629 1 595 631 1 631 630 1 596 632 1 632 631 1 597 633 1 633 632 1 598 634 1
		 634 633 1 599 635 1 635 634 1 600 636 1 636 635 1 601 637 1 637 636 1 602 638 1 638 637 1
		 603 639 1 639 638 1 604 640 1 640 639 1 605 641 1 641 640 1 606 642 1 642 641 1 607 643 1
		 643 642 1 608 644 1 644 643 1 609 645 1 645 644 1 646 682 1 682 645 1 609 646 1 610 646 1
		 611 647 1 647 646 1 612 648 1 648 647 1 613 649 1 649 648 1 614 650 1 650 649 1 615 651 1
		 651 650 1 616 652 1 652 651 1 617 653 1 653 652 1 618 654 1 654 653 1 619 655 1 655 654 1
		 620 656 1 656 655 1 621 657 1 657 656 1 622 658 1 658 657 1 623 659 1 659 658 1 624 660 1
		 660 659 1 625 661 1 661 660 1 626 662 1 662 661 1 627 663 1 663 662 1 628 664 1 664 663 1
		 629 665 1 665 664 1 630 666 1 666 665 1 631 667 1 667 666 1 632 668 1 668 667 1 633 669 1
		 669 668 1 634 670 1 670 669 1 635 671 1 671 670 1 636 672 1 672 671 1 637 673 1 673 672 1
		 638 674 1 674 673 1 639 675 1 675 674 1 640 676 1 676 675 1 641 677 1;
	setAttr ".ed[1328:1493]" 677 676 1 642 678 1 678 677 1 643 679 1 679 678 1 644 680 1
		 680 679 1 645 681 1 681 680 1 647 683 1 683 682 1 648 684 1 684 683 1 649 685 1 685 684 1
		 650 686 1 686 685 1 651 687 1 687 686 1 652 688 1 688 687 1 653 689 1 689 688 1 654 690 1
		 690 689 1 655 691 1 691 690 1 656 692 1 692 691 1 657 693 1 693 692 1 658 694 1 694 693 1
		 659 695 1 695 694 1 660 696 1 696 695 1 661 697 1 697 696 1 662 698 1 698 697 1 663 699 1
		 699 698 1 664 700 1 700 699 1 665 701 1 701 700 1 666 343 1 343 701 1 667 702 1 702 343 1
		 668 703 1 703 702 1 669 704 1 704 703 1 670 705 1 705 704 1 671 706 1 706 705 1 672 707 1
		 707 706 1 673 708 1 708 707 1 674 709 1 709 708 1 675 710 1 710 709 1 676 711 1 711 710 1
		 677 712 1 712 711 1 678 713 1 713 712 1 679 714 1 714 713 1 680 715 1 715 714 1 681 716 1
		 716 715 1 717 753 1 753 716 1 681 717 1 682 717 1 683 718 1 718 717 1 684 719 1 719 718 1
		 685 720 1 720 719 1 686 721 1 721 720 1 687 722 1 722 721 1 688 723 1 723 722 1 689 724 1
		 724 723 1 690 725 1 725 724 1 691 726 1 726 725 1 692 727 1 727 726 1 693 728 1 728 727 1
		 694 729 1 729 728 1 695 730 1 730 729 1 696 731 1 731 730 1 697 732 1 732 731 1 698 733 1
		 733 732 1 699 734 1 734 733 1 700 735 1 735 734 1 701 736 1 736 735 1 343 737 1 737 736 1
		 702 738 1 738 737 1 703 739 1 739 738 1 704 740 1 740 739 1 705 741 1 741 740 1 706 742 1
		 742 741 1 707 743 1 743 742 1 708 744 1 744 743 1 709 745 1 745 744 1 710 746 1 746 745 1
		 711 747 1 747 746 1 712 748 1 748 747 1 713 749 1 749 748 1 714 750 1 750 749 1 715 751 1
		 751 750 1 716 752 1 752 751 1 718 754 1 754 753 1 719 755 1 755 754 1 720 756 1 756 755 1
		 721 757 1 757 756 1 722 758 1 758 757 1 723 759 1 759 758 1 724 760 1;
	setAttr ".ed[1494:1659]" 760 759 1 725 761 1 761 760 1 726 762 1 762 761 1 727 763 1
		 763 762 1 728 764 1 764 763 1 729 765 1 765 764 1 730 766 1 766 765 1 731 767 1 767 766 1
		 732 768 1 768 767 1 733 769 1 769 768 1 734 770 1 770 769 1 735 771 1 771 770 1 736 772 1
		 772 771 1 737 773 1 773 772 1 738 774 1 774 773 1 739 775 1 775 774 1 740 776 1 776 775 1
		 741 777 1 777 776 1 742 778 1 778 777 1 743 779 1 779 778 1 744 780 1 780 779 1 745 781 1
		 781 780 1 746 782 1 782 781 1 747 783 1 783 782 1 748 784 1 784 783 1 749 785 1 785 784 1
		 750 786 1 786 785 1 751 787 1 787 786 1 752 788 1 788 787 1 789 825 1 825 788 1 752 789 1
		 753 789 1 754 790 1 790 789 1 755 791 1 791 790 1 756 792 1 792 791 1 757 793 1 793 792 1
		 758 794 1 794 793 1 759 795 1 795 794 1 760 796 1 796 795 1 761 797 1 797 796 1 762 798 1
		 798 797 1 763 799 1 799 798 1 764 800 1 800 799 1 765 801 1 801 800 1 766 802 1 802 801 1
		 767 803 1 803 802 1 768 804 1 804 803 1 769 805 1 805 804 1 770 806 1 806 805 1 771 807 1
		 807 806 1 772 808 1 808 807 1 773 809 1 809 808 1 774 810 1 810 809 1 775 811 1 811 810 1
		 776 812 1 812 811 1 777 813 1 813 812 1 778 814 1 814 813 1 779 815 1 815 814 1 780 816 1
		 816 815 1 781 817 1 817 816 1 782 818 1 818 817 1 783 819 1 819 818 1 784 820 1 820 819 1
		 785 821 1 821 820 1 786 822 1 822 821 1 787 823 1 823 822 1 788 824 1 824 823 1 790 826 1
		 826 825 1 791 827 1 827 826 1 792 828 1 828 827 1 793 829 1 829 828 1 794 830 1 830 829 1
		 795 831 1 831 830 1 796 832 1 832 831 1 797 833 1 833 832 1 798 834 1 834 833 1 799 835 1
		 835 834 1 800 836 1 836 835 1 801 837 1 837 836 1 802 838 1 838 837 1 803 839 1 839 838 1
		 804 840 1 840 839 1 805 841 1 841 840 1 806 842 1 842 841 1 807 843 1;
	setAttr ".ed[1660:1825]" 843 842 1 808 844 1 844 843 1 809 845 1 845 844 1 810 846 1
		 846 845 1 811 847 1 847 846 1 812 848 1 848 847 1 813 849 1 849 848 1 814 850 1 850 849 1
		 815 851 1 851 850 1 816 852 1 852 851 1 817 853 1 853 852 1 818 854 1 854 853 1 819 855 1
		 855 854 1 820 856 1 856 855 1 821 857 1 857 856 1 822 858 1 858 857 1 823 859 1 859 858 1
		 824 860 1 860 859 1 861 897 1 897 860 1 824 861 1 825 861 1 826 862 1 862 861 1 827 863 1
		 863 862 1 828 864 1 864 863 1 829 865 1 865 864 1 830 866 1 866 865 1 831 867 1 867 866 1
		 832 868 1 868 867 1 833 869 1 869 868 1 834 870 1 870 869 1 835 871 1 871 870 1 836 872 1
		 872 871 1 837 873 1 873 872 1 838 874 1 874 873 1 839 875 1 875 874 1 840 876 1 876 875 1
		 841 877 1 877 876 1 842 878 1 878 877 1 843 879 1 879 878 1 844 880 1 880 879 1 845 881 1
		 881 880 1 846 882 1 882 881 1 847 883 1 883 882 1 848 884 1 884 883 1 849 885 1 885 884 1
		 850 886 1 886 885 1 851 887 1 887 886 1 852 888 1 888 887 1 853 889 1 889 888 1 854 890 1
		 890 889 1 855 891 1 891 890 1 856 892 1 892 891 1 857 893 1 893 892 1 858 894 1 894 893 1
		 859 895 1 895 894 1 860 896 1 896 895 1 862 898 1 898 897 1 863 899 1 899 898 1 864 900 1
		 900 899 1 865 901 1 901 900 1 866 902 1 902 901 1 867 903 1 903 902 1 868 904 1 904 903 1
		 869 905 1 905 904 1 870 906 1 906 905 1 871 907 1 907 906 1 872 908 1 908 907 1 873 909 1
		 909 908 1 874 910 1 910 909 1 875 911 1 911 910 1 876 912 1 912 911 1 877 913 1 913 912 1
		 878 914 1 914 913 1 879 915 1 915 914 1 880 916 1 916 915 1 881 917 1 917 916 1 882 918 1
		 918 917 1 883 919 1 919 918 1 884 920 1 920 919 1 885 921 1 921 920 1 886 922 1 922 921 1
		 887 923 1 923 922 1 888 924 1 924 923 1 889 925 1 925 924 1 890 926 1;
	setAttr ".ed[1826:1991]" 926 925 1 891 927 1 927 926 1 892 928 1 928 927 1 893 929 1
		 929 928 1 894 930 1 930 929 1 895 931 1 931 930 1 896 932 1 932 931 1 933 969 1 969 932 1
		 896 933 1 897 933 1 898 934 1 934 933 1 899 935 1 935 934 1 900 936 1 936 935 1 901 937 1
		 937 936 1 902 938 1 938 937 1 903 939 1 939 938 1 904 940 1 940 939 1 905 941 1 941 940 1
		 906 942 1 942 941 1 907 943 1 943 942 1 908 944 1 944 943 1 909 945 1 945 944 1 910 946 1
		 946 945 1 911 947 1 947 946 1 912 948 1 948 947 1 913 949 1 949 948 1 914 950 1 950 949 1
		 915 951 1 951 950 1 916 952 1 952 951 1 917 953 1 953 952 1 918 954 1 954 953 1 919 955 1
		 955 954 1 920 956 1 956 955 1 921 957 1 957 956 1 922 958 1 958 957 1 923 959 1 959 958 1
		 924 960 1 960 959 1 925 961 1 961 960 1 926 962 1 962 961 1 927 963 1 963 962 1 928 964 1
		 964 963 1 929 965 1 965 964 1 930 966 1 966 965 1 931 967 1 967 966 1 932 968 1 968 967 1
		 934 970 1 970 969 1 935 971 1 971 970 1 936 972 1 972 971 1 937 973 1 973 972 1 938 974 1
		 974 973 1 939 975 1 975 974 1 940 976 1 976 975 1 941 977 1 977 976 1 942 978 1 978 977 1
		 943 979 1 979 978 1 944 980 1 980 979 1 945 981 1 981 980 1 946 982 1 982 981 1 947 983 1
		 983 982 1 948 984 1 984 983 1 949 985 1 985 984 1 950 986 1 986 985 1 951 987 1 987 986 1
		 952 988 1 988 987 1 953 989 1 989 988 1 954 990 1 990 989 1 955 991 1 991 990 1 956 992 1
		 992 991 1 957 993 1 993 992 1 958 994 1 994 993 1 959 995 1 995 994 1 960 996 1 996 995 1
		 961 997 1 997 996 1 962 998 1 998 997 1 963 999 1 999 998 1 964 1000 1 1000 999 1
		 965 1001 1 1001 1000 1 966 1002 1 1002 1001 1 967 1003 1 1003 1002 1 968 1004 1 1004 1003 1
		 1005 1144 1 1144 1004 1 968 1005 1 969 1005 1 970 1006 1 1006 1005 1 971 1007 1 1007 1006 1
		 972 1008 1;
	setAttr ".ed[1992:2157]" 1008 1007 1 973 1009 1 1009 1008 1 974 1010 1 1010 1009 1
		 975 1011 1 1011 1010 1 976 1012 1 1012 1011 1 977 1013 1 1013 1012 1 978 1014 1 1014 1013 1
		 979 1118 1 1118 1014 1 980 1119 1 1119 1118 1 981 1120 1 1120 1119 1 982 1121 1 1121 1120 1
		 983 1122 1 1122 1121 1 984 1123 1 1123 1122 1 985 1124 1 1124 1123 1 986 1125 1 1125 1124 1
		 987 1126 1 1126 1125 1 988 1127 1 1127 1126 1 989 1128 1 1128 1127 1 990 1129 1 1129 1128 1
		 991 1130 1 1130 1129 1 992 1131 1 1131 1130 1 993 1132 1 1132 1131 1 994 1133 1 1133 1132 1
		 995 1134 1 1134 1133 1 996 1135 1 1135 1134 1 997 1136 1 1136 1135 1 998 1137 1 1137 1136 1
		 999 1138 1 1138 1137 1 1000 1139 1 1139 1138 1 1001 1140 1 1140 1139 1 1002 1141 1
		 1141 1140 1 1003 1142 1 1142 1141 1 1004 1143 1 1143 1142 1 1006 1145 1 1145 1144 1
		 1007 1146 1 1146 1145 1 1008 1147 1 1147 1146 1 1009 1148 1 1148 1147 1 1010 1149 1
		 1149 1148 1 1011 1150 1 1150 1149 1 1012 1151 1 1151 1150 1 1013 1152 1 1152 1151 1
		 1014 1153 1 1153 1152 1 1118 1154 1 1154 1153 1 1119 1155 1 1155 1154 1 1120 1156 1
		 1156 1155 1 1121 1157 1 1157 1156 1 1122 1158 1 1158 1157 1 1123 1159 1 1159 1158 1
		 1124 1160 1 1160 1159 1 1125 1161 1 1161 1160 1 1126 1162 1 1162 1161 1 1127 1163 1
		 1163 1162 1 1128 1164 1 1164 1163 1 1129 1165 1 1165 1164 1 1130 1166 1 1166 1165 1
		 1131 1117 1 1117 1166 1 1132 1116 1 1116 1117 1 1133 1115 1 1115 1116 1 1134 1114 1
		 1114 1115 1 1135 1113 1 1113 1114 1 1136 1112 1 1112 1113 1 1137 1111 1 1111 1112 1
		 1138 1110 1 1110 1111 1 1139 1109 1 1109 1110 1 1075 1048 1 1031 1076 1 1076 1075 1
		 1140 1108 1 1108 1109 1 1143 1105 1 1105 1106 1 1106 1142 1 1104 1065 1 1065 1105 1
		 1143 1104 1 1144 1104 1 1145 1103 1 1103 1104 1 1146 1102 1 1102 1103 1 1147 1101 1
		 1101 1102 1 1148 1100 1 1100 1101 1 1149 1099 1 1099 1100 1 1150 1098 1 1098 1099 1
		 1151 1097 1 1097 1098 1 1152 1096 1 1096 1097 1 1153 1095 1 1095 1096 1 1154 1094 1
		 1094 1095 1 1155 1093 1 1093 1094 1 1156 1092 1 1092 1093 1 1157 1091 1 1091 1092 1
		 1158 1090 1;
	setAttr ".ed[2158:2323]" 1090 1091 1 1159 1089 1 1089 1090 1 1160 1088 1 1088 1089 1
		 1161 1087 1 1162 1086 1 1086 1087 1 1163 1085 1 1085 1086 1 1164 1084 1 1084 1085 1
		 1165 1083 1 1083 1084 1 1166 1082 1 1082 1083 1 1117 1081 1 1081 1082 1 1116 1080 1
		 1080 1081 1 1115 1079 1 1079 1080 1 1114 1078 1 1078 1079 1 1113 1077 1 1077 1078 1
		 1112 1076 1 1076 1077 1 1111 1075 1 1110 1074 1 1074 1075 1 1109 1073 1 1073 1074 1
		 1108 1072 1 1072 1073 1 1071 1072 1 1108 1107 1 1105 1069 1 1069 1070 1 1030 1069 1
		 1070 1067 1 1067 1068 1 1068 1071 1 1069 1066 1 1066 1067 1 1103 1064 1 1019 322 1
		 323 1020 1 1020 1019 1 1026 329 1 1027 1026 1 350 1047 1 1047 1046 1 1021 1020 1
		 1036 338 1 1037 1036 1 1066 352 1 353 1067 1 344 1041 1 1041 1040 1 321 322 1 1019 1018 1
		 337 1035 1 1035 1034 1 1066 1025 1 1048 1047 1 345 1042 1 1042 1041 1 1036 1035 1
		 1026 1044 1 1032 1077 1 1044 1050 1 1050 1049 1 1107 1141 1 1051 1050 1 1026 1051 1
		 1052 1051 1 1027 1052 1 1053 1052 1 1028 1053 1 1054 1053 1 1029 1054 1 1055 1054 1
		 1015 1055 1 1056 1055 1 1016 1056 1 1057 1056 1 1017 1057 1 1058 1057 1 1018 1058 1
		 1059 1058 1 1019 1059 1 1060 1059 1 1020 1060 1 1061 1060 1 1021 1061 1 1062 1061 1
		 1022 1062 1 1063 1062 1 1023 1063 1 1064 1063 1 1045 1072 1 1046 1073 1 1047 1074 1
		 1033 1078 1 1034 1079 1 1035 1080 1 1036 1081 1 1037 1082 1 1038 1083 1 1039 1084 1
		 1040 1085 1 1041 1086 1 1050 1089 1 1051 1090 1 1102 1063 1 1101 1062 1 1100 1061 1
		 1099 1060 1 1098 1059 1 1097 1058 1 1096 1057 1 1095 1056 1 1094 1055 1 1093 1054 1
		 1092 1053 1 1091 1052 1 1240 1234 1 1234 1512 1 1512 1299 1 1299 1240 1 1518 1517 1
		 1517 1341 1 1341 1318 1 1318 1518 1 1235 1509 1 1509 1392 1 1392 1511 1 1511 1235 1
		 1515 1277 1 1277 1392 1 1509 1515 1 1541 1387 1 1387 1277 1 1515 1541 1 1453 1172 1
		 1172 1171 1 1171 1454 1 1454 1453 1 1520 1317 1 1317 1390 1 1390 1540 1 1540 1520 1
		 1390 1387 1 1541 1540 1 1383 1384 1 1384 1508 1 1508 1507 1 1507 1383 1 1543 1254 1
		 1254 1310 1 1310 1342 1 1342 1543 1 1218 1568 1 1568 1310 1 1254 1218 1;
	setAttr ".ed[2324:2489]" 1356 1357 1 1357 1452 1 1452 1416 1 1416 1356 1 1442 1565 1
		 1565 1568 1 1218 1442 1 1365 1394 1 1394 1393 1 1393 1366 1 1366 1365 1 1446 1364 1
		 1364 1256 1 1256 1443 1 1443 1446 1 1256 1565 1 1442 1443 1 1448 1278 1 1278 1394 1
		 1365 1448 1 1413 1381 1 1381 1507 1 1507 1395 1 1395 1413 1 1361 1383 1 1381 1361 1
		 1335 1386 1 1386 1383 1 1361 1335 1 1415 1414 1 1414 1408 1 1408 1409 1 1409 1415 1
		 1339 1415 1 1409 1336 1 1336 1339 1 1409 1386 1 1335 1336 1 1173 1192 1 1192 1281 1
		 1281 1259 1 1259 1173 1 1288 1764 1 1764 1763 1 1763 1425 1 1425 1288 1 1315 1294 1
		 1294 1172 1 1453 1315 1 1291 1169 1 1169 1172 1 1294 1291 1 1183 1296 1 1296 1169 1
		 1291 1183 1 1296 1301 1 1301 1170 1 1170 1169 1 1179 1258 1 1258 1191 1 1191 1182 1
		 1182 1179 1 1367 1778 1 1778 1779 1 1779 1348 1 1348 1367 1 1191 1296 1 1183 1182 1
		 1208 1203 1 1203 1535 1 1535 1560 1 1560 1208 1 1185 1196 1 1196 1207 1 1207 1282 1
		 1282 1185 1 1198 1204 1 1204 1207 1 1196 1198 1 1215 1226 1 1226 1204 1 1198 1215 1
		 1226 1225 1 1225 1205 1 1205 1204 1 1211 1561 1 1561 1223 1 1223 1214 1 1214 1211 1
		 1223 1226 1 1215 1214 1 1217 1228 1 1228 1239 1 1239 1534 1 1534 1217 1 1230 1236 1
		 1236 1239 1 1228 1230 1 1246 1311 1 1311 1236 1 1230 1246 1 1317 1316 1 1316 1389 1
		 1389 1390 1 1242 1298 1 1298 1194 1 1194 1245 1 1245 1242 1 1194 1311 1 1246 1245 1
		 1539 1311 1 1194 1538 1 1538 1539 1 1239 1238 1 1238 1533 1 1533 1534 1 1659 1877 1
		 1877 1878 1 1878 1612 1 1612 1659 1 1499 1528 1 1528 1506 1 1506 1293 1 1293 1499 1
		 1815 1814 1 1814 1551 1 1551 1285 1 1285 1815 1 1816 1815 1 1285 1279 1 1279 1816 1
		 1240 1249 1 1249 1235 1 1235 1234 1 1208 1216 1 1216 1217 1 1217 1203 1 1984 1985 1
		 1985 1316 1 1316 1319 1 1319 1984 1 1661 1492 1 1492 1663 1 1663 1660 1 1660 1661 1
		 1464 1489 1 1489 1493 1 1493 1465 1 1465 1464 1 1493 1495 1 1495 1466 1 1466 1465 1
		 1469 1669 1 1669 1492 1 1661 1469 1 1435 1525 1 1525 1523 1 1523 1436 1 1436 1435 1
		 1434 1527 1 1527 1525 1 1435 1434 1 1675 1548 1 1548 1677 1 1677 1676 1 1676 1675 1;
	setAttr ".ed[2490:2655]" 1432 1545 1 1545 1549 1 1549 1433 1 1433 1432 1 1549 1527 1
		 1434 1433 1 1674 1683 1 1683 1548 1 1675 1674 1 1175 1572 1 1572 1570 1 1570 1430 1
		 1430 1175 1 1174 1574 1 1574 1572 1 1175 1174 1 1694 1271 1 1271 1690 1 1690 1695 1
		 1695 1694 1 1488 1274 1 1274 1270 1 1270 1438 1 1438 1488 1 1270 1574 1 1174 1438 1
		 1693 1684 1 1684 1271 1 1694 1693 1 1485 1462 1 1462 1167 1 1167 1486 1 1486 1485 1
		 1484 1460 1 1460 1462 1 1485 1484 1 1437 1428 1 1428 1475 1 1475 1716 1 1716 1437 1
		 1482 1440 1 1440 1427 1 1427 1483 1 1483 1482 1 1427 1460 1 1484 1483 1 1718 1698 1
		 1698 1428 1 1437 1718 1 1479 1404 1 1404 1406 1 1406 1480 1 1480 1479 1 1478 1402 1
		 1402 1404 1 1479 1478 1 1631 1377 1 1377 1639 1 1639 1630 1 1630 1631 1 1476 1380 1
		 1380 1376 1 1376 1477 1 1477 1476 1 1376 1402 1 1478 1477 1 1711 1680 1 1680 1377 1
		 1631 1711 1 1473 1351 1 1351 1353 1 1353 1474 1 1474 1473 1 1472 1349 1 1349 1351 1
		 1473 1472 1 1323 1330 1 1330 1421 1 1421 1264 1 1264 1323 1 1470 1333 1 1333 1329 1
		 1329 1471 1 1471 1470 1 1329 1349 1 1472 1471 1 1706 1615 1 1615 1330 1 1323 1706 1
		 1467 1307 1 1307 1308 1 1308 1468 1 1468 1467 1 1495 1307 1 1467 1466 1 1518 1542 1
		 1542 1543 1 1543 1517 1 1448 1441 1 1441 1413 1 1413 1278 1 1356 1334 1 1334 1315 1
		 1315 1357 1 1185 1192 1 1173 1184 1 1184 1185 1 1249 1248 1 1248 1509 1 1247 1516 1
		 1516 1514 1 1514 1248 1 1248 1247 1 1516 1564 1 1564 1521 1 1521 1514 1 1544 1199 1
		 1199 1542 1 1542 1519 1 1519 1544 1 1563 1544 1 1519 1537 1 1537 1563 1 1564 1563 1
		 1537 1521 1 1199 1450 1 1450 1255 1 1255 1542 1 1450 1449 1 1449 1220 1 1220 1255 1
		 1449 1410 1 1410 1445 1 1445 1220 1 1412 1360 1 1360 1441 1 1441 1447 1 1447 1412 1
		 1411 1412 1 1447 1444 1 1444 1411 1 1410 1411 1 1444 1445 1 1360 1359 1 1359 1382 1
		 1382 1441 1 1359 1358 1 1358 1362 1 1362 1382 1 1358 1312 1 1312 1338 1 1338 1362 1
		 1314 1290 1 1290 1334 1 1334 1355 1 1355 1314 1 1313 1314 1 1355 1337 1 1337 1313 1
		 1312 1313 1 1337 1338 1 1290 1209 1 1209 1295 1 1295 1334 1 1209 1193 1 1193 1292 1;
	setAttr ".ed[2656:2821]" 1292 1295 1 1193 1189 1 1189 1180 1 1180 1292 1 1187 1200 1
		 1200 1184 1 1184 1178 1 1178 1187 1 1188 1187 1 1178 1181 1 1181 1188 1 1189 1188 1
		 1181 1180 1 1200 1201 1 1201 1195 1 1195 1184 1 1201 1202 1 1202 1197 1 1197 1195 1
		 1202 1222 1 1222 1212 1 1212 1197 1 1219 1231 1 1231 1216 1 1216 1210 1 1210 1219 1
		 1221 1219 1 1210 1213 1 1213 1221 1 1222 1221 1 1213 1212 1 1231 1232 1 1232 1227 1
		 1227 1216 1 1232 1233 1 1233 1229 1 1229 1227 1 1233 1253 1 1253 1243 1 1243 1229 1
		 1251 1250 1 1250 1249 1 1249 1241 1 1241 1251 1 1252 1251 1 1241 1244 1 1244 1252 1
		 1253 1252 1 1244 1243 1 1990 1991 1 1991 1513 1 1513 1510 1 1510 1990 1 1387 1388 1
		 1388 1276 1 1276 1277 1 1256 1275 1 1275 1566 1 1566 1565 1 1508 1396 1 1396 1395 1
		 1514 1515 1 1521 1541 1 1518 1520 1 1520 1519 1 1571 1284 1 1284 1176 1 1176 1569 1
		 1569 1571 1 1682 1672 1 1672 1556 1 1556 1547 1 1547 1682 1 1550 1557 1 1557 1552 1
		 1552 1526 1 1526 1550 1 1342 1341 1 1982 1983 1 1983 1340 1 1340 1343 1 1343 1982 1
		 1318 1317 1 1568 1567 1 1567 1302 1 1302 1310 1 1540 1537 1 1255 1254 1 1546 1553 1
		 1553 1557 1 1550 1546 1 1556 1679 1 1679 1678 1 1678 1547 1 1552 1532 1 1532 1524 1
		 1524 1526 1 1566 1567 1 1395 1394 1 1276 1391 1 1391 1392 1 1364 1363 1 1363 1275 1
		 1220 1218 1 1445 1442 1 1448 1446 1 1446 1447 1 1532 1530 1 1530 1522 1 1522 1524 1
		 1668 1671 1 1671 1503 1 1503 1491 1 1491 1668 1 1494 1504 1 1504 1499 1 1499 1496 1
		 1496 1494 1 1839 1840 1 1840 1528 1 1528 1505 1 1505 1839 1 1452 1451 1 1451 1417 1
		 1417 1416 1 1365 1364 1 1974 1975 1 1975 1393 1 1393 1396 1 1396 1974 1 1443 1444 1
		 1382 1381 1 1490 1500 1 1500 1504 1 1494 1490 1 1503 1665 1 1665 1664 1 1664 1491 1
		 1658 1876 1 1876 1877 1 1659 1658 1 1408 1385 1 1385 1386 1 1391 1510 1 1510 1511 1
		 1389 1388 1 1385 1384 1 1362 1361 1 1338 1335 1 1356 1339 1 1339 1355 1 1981 1982 1
		 1343 1302 1 1302 1981 1 1297 1298 1 1298 1299 1 1299 1300 1 1300 1297 1 1989 1990 1
		 1391 1989 1 1453 1452 1 2016 2017 1 2017 1414 1 1414 1417 1 1417 2016 1 1416 1415 1;
	setAttr ".ed[2822:2987]" 1207 1206 1 1206 1283 1 1283 1282 1 1336 1337 1 1295 1294 1
		 1498 1303 1 1303 1305 1 1305 1304 1 1304 1498 1 1629 1621 1 1621 1613 1 1613 1322 1
		 1322 1629 1 1321 1320 1 1320 1306 1 1306 1326 1 1326 1321 1 1281 1280 1 1280 1260 1
		 1260 1259 1 1539 1237 1 1237 1236 1 1343 1342 1 1191 1190 1 1190 1301 1 1292 1291 1
		 1180 1183 1 1173 1179 1 1179 1178 1 1495 1496 1 1496 1497 1 1497 1307 1 1497 1309 1
		 1309 1308 1 1615 1614 1 1614 1331 1 1331 1330 1 1282 1281 1 1170 1171 1 1259 1258 1
		 2008 2009 1 2009 1257 1 1257 1260 1 1260 2008 1 1182 1181 1 1195 1196 1 1657 1875 1
		 1875 1876 1 1658 1657 1 1843 1844 1 1844 1305 1 1303 1843 1 1656 1874 1 1874 1875 1
		 1657 1656 1 1258 1257 1 1257 1190 1 1997 1998 1 1998 1533 1 1238 1997 1 1297 1538 1
		 2006 2007 1 2007 1280 1 1280 1283 1 1283 2006 1 1197 1198 1 1212 1215 1 1208 1211 1
		 1211 1210 1 1318 1319 1 1325 1324 1 1324 1320 1 1321 1325 1 1613 1637 1 1637 1555 1
		 1555 1322 1 1534 1535 1 1205 1206 1 1560 1561 1 2000 2001 1 2001 1562 1 1562 1559 1
		 1559 2000 1 1214 1213 1 1227 1228 1 1326 1327 1 1327 1345 1 1345 1344 1 1344 1326 1
		 1329 1328 1 1328 1350 1 1350 1349 1 1333 1332 1 1332 1328 1 1561 1562 1 1562 1224 1
		 1224 1223 1 1224 1225 1 1341 1340 1 1340 1319 1 1229 1230 1 1243 1246 1 1240 1242 1
		 1242 1241 1 1331 1502 1 1502 1421 1 1863 1846 1 1846 1320 1 1324 1863 1 1275 1978 1
		 1978 1979 1 1979 1566 1 1511 1512 1 1237 1238 1 1512 1513 1 1513 1300 1 1245 1244 1
		 1250 1247 1 1973 1974 1 1508 1973 1 1345 1347 1 1347 1346 1 1346 1344 1 1700 1697 1
		 1697 1667 1 1667 1369 1 1369 1700 1 1368 1367 1 1348 1373 1 1373 1368 1 1350 1352 1
		 1352 1351 1 1551 1552 1 1552 1279 1 1306 1286 1 1286 1327 1 1348 1287 1 1287 1374 1
		 1374 1373 1 1424 1401 1 1401 1288 1 1425 1424 1 1268 1267 1 1267 1459 1 1459 1289 1
		 1289 1268 1 1838 1839 1 1505 1501 1 1501 1838 1 1293 1303 1 1498 1499 1 1497 1498 1
		 1304 1309 1 1614 1629 1 1322 1331 1 1328 1321 1 1326 1350 1 1332 1325 1 1555 1502 1
		 1344 1352 1 1346 1354 1 1354 1352 1 1673 1700 1 1369 1378 1 1378 1673 1 1375 1368 1;
	setAttr ".ed[2988:3153]" 1373 1403 1 1403 1375 1 1379 1372 1 1372 1368 1 1375 1379 1
		 1369 1647 1 1647 1645 1 1645 1378 1 1373 1397 1 1397 1405 1 1405 1403 1 1397 1399 1
		 1399 1407 1 1407 1405 1 1699 1696 1 1696 1420 1 1420 1429 1 1429 1699 1 1426 1419 1
		 1419 1424 1 1424 1461 1 1461 1426 1 1439 1423 1 1423 1419 1 1426 1439 1 1420 1487 1
		 1487 1481 1 1481 1429 1 1424 1455 1 1455 1463 1 1463 1461 1 1455 1457 1 1457 1186 1
		 1186 1463 1 1685 1691 1 1691 1263 1 1263 1272 1 1272 1685 1 1269 1262 1 1262 1267 1
		 1267 1573 1 1573 1269 1 1273 1266 1 1266 1262 1 1269 1273 1 1263 1688 1 1688 1689 1
		 1689 1272 1 1267 1284 1 1571 1573 1 1492 1491 1 1664 1663 1 1489 1490 1 1494 1493 1
		 1503 1646 1 1646 1666 1 1666 1665 1 1500 1501 1 1505 1504 1 1991 1992 1 1992 1300 1
		 1813 1812 1 1812 1529 1 1529 1531 1 1531 1813 1 1983 1984 1 1669 1668 1 1525 1524 1
		 1522 1523 1 1527 1526 1 1671 1670 1 1670 1646 1 1532 1531 1 1529 1530 1 1536 1535 1
		 1533 1536 1 1994 1995 1 1995 1539 1 1538 1994 1 2001 2002 1 2002 1224 1 1548 1547 1
		 1678 1677 1 1545 1546 1 1550 1549 1 1551 1531 1 1556 1681 1 1681 1653 1 1653 1679 1
		 1553 1554 1 1554 1558 1 1558 1557 1 1560 1559 1 1656 2005 1 2005 2004 1 2004 1655 1
		 1655 1656 1 1796 1795 1 1795 1177 1 1177 1168 1 1168 1796 1 1683 1682 1 1572 1571 1
		 1569 1570 1 1574 1573 1 1558 1279 1 1672 1655 1 1655 1681 1 1284 1168 1 1177 1176 1
		 1536 1559 1 1801 1800 1 1800 1261 1 1261 1265 1 1265 1801 1 1271 1272 1 1689 1690 1
		 1274 1273 1 1269 1270 1 1268 1168 1 1263 1686 1 1686 1687 1 1687 1688 1 1266 1265 1
		 1261 1262 1 2004 2003 1 2003 1681 1 1762 1761 1 1761 1458 1 1458 1456 1 1456 1762 1
		 2003 2002 1 2002 1653 1 1684 1685 1 1462 1463 1 1186 1167 1 1460 1461 1 1261 1459 1
		 1691 1692 1 1692 1686 1 1455 1456 1 1458 1457 1 1454 1451 1 2007 2008 1 2005 2006 1
		 1206 2005 1 1767 1766 1 1766 1418 1 1418 1422 1 1422 1767 1 1428 1429 1 1481 1475 1
		 1440 1439 1 1426 1427 1 1425 1456 1 1420 1622 1 1622 1701 1 1701 1487 1 1423 1422 1
		 1418 1419 1 1652 1894 1 1894 1893 1 1893 1653 1 1653 1652 1 1782 1783 1 1783 1400 1;
	setAttr ".ed[3154:3319]" 1400 1398 1 1398 1782 1 1651 1895 1 1895 1894 1 1652 1651 1
		 1698 1699 1 1404 1405 1 1407 1406 1 1402 1403 1 1418 1401 1 1696 1623 1 1623 1622 1
		 1397 1398 1 1400 1399 1 1975 1976 1 1976 1366 1 2015 2016 1 1451 2015 1 1777 1778 1
		 1367 1371 1 1371 1777 1 1377 1378 1 1645 1639 1 1380 1379 1 1375 1376 1 1374 1398 1
		 1667 1654 1 1654 1647 1 1372 1371 1 1366 1363 1 1979 1980 1 1980 1567 1 1850 1851 1
		 1851 1347 1 1345 1850 1 1763 1762 1 1680 1673 1 1354 1353 1 1231 1576 1 1576 1575 1
		 1575 1232 1 1575 1577 1 1577 1233 1 1577 1578 1 1578 1253 1 1578 1579 1 1579 1252 1
		 1579 1580 1 1580 1251 1 1580 1581 1 1581 1250 1 1581 1582 1 1582 1247 1 1582 1583 1
		 1583 1516 1 1583 1584 1 1584 1564 1 1584 1585 1 1585 1563 1 1585 1586 1 1586 1544 1
		 1586 1587 1 1587 1199 1 1587 1588 1 1588 1450 1 1588 1589 1 1589 1449 1 1589 1590 1
		 1590 1410 1 1590 1591 1 1591 1411 1 1591 1592 1 1592 1412 1 1592 1593 1 1593 1360 1
		 1593 1594 1 1594 1359 1 1594 1595 1 1595 1358 1 1595 1596 1 1596 1312 1 1596 1597 1
		 1597 1313 1 1597 1598 1 1598 1314 1 1598 1599 1 1599 1290 1 1599 1600 1 1600 1209 1
		 1600 1601 1 1601 1193 1 1601 1602 1 1602 1189 1 1602 1603 1 1603 1188 1 1603 1604 1
		 1604 1187 1 1604 1605 1 1605 1200 1 1605 1606 1 1606 1201 1 1606 1607 1 1607 1202 1
		 1607 1608 1 1608 1222 1 1608 1609 1 1609 1221 1 1609 1610 1 1610 1219 1 1610 1576 1
		 1576 1611 1 1611 1575 1 1610 1611 1 1609 1611 1 1608 1611 1 1607 1611 1 1606 1611 1
		 1605 1611 1 1604 1611 1 1603 1611 1 1602 1611 1 1601 1611 1 1600 1611 1 1599 1611 1
		 1598 1611 1 1597 1611 1 1596 1611 1 1595 1611 1 1594 1611 1 1593 1611 1 1592 1611 1
		 1591 1611 1 1590 1611 1 1589 1611 1 1588 1611 1 1587 1611 1 1586 1611 1 1585 1611 1
		 1584 1611 1 1583 1611 1 1582 1611 1 1581 1611 1 1580 1611 1 1579 1611 1 1578 1611 1
		 1577 1611 1 1687 2010 1 2010 2009 1 2009 1612 1 1612 1687 1 1686 2011 1 2011 2010 1
		 1692 2012 1 2012 2011 1 1616 2013 1 2013 2012 1 1692 1616 1 1617 2014 1 2014 2013 1
		 1616 1617 1 1618 2015 1 2015 2014 1 1617 1618 1 1618 1906 1 1906 1905 1 1905 1619 1;
	setAttr ".ed[3320:3485]" 1619 1618 1 1905 1904 1 1904 1620 1 1620 1619 1 1701 2018 1
		 2018 2017 1 2017 1620 1 1620 1701 1 1622 2019 1 2019 2018 1 1623 1972 1 1972 2019 1
		 1624 1973 1 1973 1972 1 1623 1624 1 1624 1928 1 1928 1929 1 1929 1625 1 1625 1624 1
		 1929 1930 1 1930 1626 1 1626 1625 1 1930 1931 1 1931 1627 1 1627 1626 1 1628 1977 1
		 1977 1976 1 1976 1627 1 1627 1628 1 1654 1978 1 1978 1977 1 1628 1654 1 1651 2000 1
		 2000 1999 1 1999 1650 1 1650 1651 1 1999 1998 1 1998 1649 1 1649 1650 1 1632 1981 1
		 1981 1980 1 1980 1697 1 1697 1632 1 1632 1946 1 1946 1947 1 1947 1633 1 1633 1632 1
		 1947 1948 1 1948 1634 1 1634 1633 1 1948 1949 1 1949 1635 1 1635 1634 1 1949 1950 1
		 1950 1636 1 1636 1635 1 1637 1986 1 1986 1985 1 1985 1636 1 1636 1637 1 1613 1987 1
		 1987 1986 1 1621 1988 1 1988 1987 1 1640 1989 1 1989 1988 1 1621 1640 1 1640 1964 1
		 1964 1965 1 1965 1641 1 1641 1640 1 1965 1966 1 1966 1642 1 1642 1641 1 1966 1967 1
		 1967 1643 1 1643 1642 1 1644 1993 1 1993 1992 1 1992 1643 1 1643 1644 1 1666 1994 1
		 1994 1993 1 1644 1666 1 1648 1898 1 1898 1897 1 1897 1649 1 1649 1648 1 1670 1996 1
		 1996 1995 1 1995 1646 1 1648 1997 1 1997 1996 1 1670 1648 1 1663 1954 1 1954 1955 1
		 1955 1660 1 1680 1942 1 1942 1943 1 1943 1673 1 1469 1885 1 1885 1884 1 1884 1669 1
		 1421 1936 1 1936 1937 1 1937 1264 1 1668 1883 1 1883 1882 1 1882 1671 1 1665 1970 1
		 1970 1971 1 1971 1664 1 1971 1954 1 1666 1969 1 1969 1970 1 1555 1952 1 1952 1953 1
		 1953 1502 1 1884 1883 1 1614 1961 1 1961 1962 1 1962 1629 1 1882 1899 1 1899 1670 1
		 1677 1890 1 1890 1889 1 1889 1676 1 1654 1933 1 1933 1934 1 1934 1647 1 1674 1869 1
		 1869 1870 1 1870 1683 1 1645 1935 1 1935 1918 1 1918 1639 1 1682 1871 1 1871 1872 1
		 1872 1672 1 1679 1892 1 1892 1891 1 1891 1678 1 1891 1890 1 1893 1892 1 1953 1936 1
		 1870 1871 1 1637 1951 1 1951 1952 1 1872 1873 1 1873 1655 1 1690 1864 1 1864 1865 1
		 1865 1695 1 1934 1935 1 1693 1913 1 1913 1912 1 1912 1684 1 1943 1944 1 1944 1700 1
		 1685 1911 1 1911 1910 1 1910 1691 1 1688 1880 1 1880 1881 1 1881 1689 1 1881 1864 1;
	setAttr ".ed[3486:3651]" 1687 1879 1 1879 1880 1 1615 1960 1 1960 1961 1 1912 1911 1
		 1962 1963 1 1963 1621 1 1910 1909 1 1909 1692 1 1475 1900 1 1900 1917 1 1917 1716 1
		 1944 1945 1 1945 1697 1 1718 1923 1 1923 1924 1 1924 1698 1 1711 1941 1 1941 1942 1
		 1699 1925 1 1925 1926 1 1926 1696 1 1487 1902 1 1902 1901 1 1901 1481 1 1901 1900 1
		 1701 1903 1 1903 1902 1 1918 1919 1 1919 1630 1 1924 1925 1 1706 1959 1 1959 1960 1
		 1926 1927 1 1927 1623 1 1430 1809 1 1809 1808 1 1808 1175 1 1808 1807 1 1807 1174 1
		 1807 1806 1 1806 1438 1 1806 1805 1 1805 1488 1 1471 1858 1 1858 1859 1 1859 1470 1
		 1472 1857 1 1857 1858 1 1473 1856 1 1856 1857 1 1474 1855 1 1855 1856 1 1486 1757 1
		 1757 1756 1 1756 1485 1 1756 1773 1 1773 1484 1 1773 1772 1 1772 1483 1 1772 1771 1
		 1771 1482 1 1480 1787 1 1787 1788 1 1788 1479 1 1788 1789 1 1789 1478 1 1789 1790 1
		 1790 1477 1 1790 1791 1 1791 1476 1 1468 1830 1 1830 1831 1 1831 1467 1 1831 1832 1
		 1832 1466 1 1832 1833 1 1833 1465 1 1833 1834 1 1834 1464 1 1436 1826 1 1826 1825 1
		 1825 1435 1 1825 1824 1 1824 1434 1 1824 1823 1 1823 1433 1 1823 1822 1 1822 1432 1
		 1431 1721 1 1721 1720 0 1720 1370 1 1370 1431 1 1638 1722 1 1722 1721 0 1431 1638 1
		 1469 1723 1 1723 1722 0 1638 1469 1 1661 1724 1 1724 1723 0 1660 1725 1 1725 1724 0
		 1662 1726 1 1726 1725 0 1660 1662 1 1703 1727 1 1727 1726 0 1662 1703 1 1707 1728 1
		 1728 1727 0 1703 1707 1 1706 1729 1 1729 1728 0 1707 1706 1 1323 1730 1 1730 1729 0
		 1264 1731 1 1731 1730 0 1708 1732 1 1732 1731 0 1264 1708 1 1709 1733 1 1733 1732 0
		 1708 1709 1 1710 1734 1 1734 1733 0 1709 1710 1 1711 1735 1 1735 1734 0 1710 1711 1
		 1631 1736 1 1736 1735 0 1630 1737 1 1737 1736 0 1713 1738 1 1738 1737 0 1630 1713 1
		 1719 1739 1 1739 1738 0 1713 1719 1 1717 1740 1 1740 1739 0 1719 1717 1 1718 1741 1
		 1741 1740 0 1717 1718 1 1437 1742 1 1742 1741 0 1716 1743 1 1743 1742 0 1715 1744 1
		 1744 1743 0 1716 1715 1 1714 1745 1 1745 1744 0 1715 1714 1 1712 1746 1 1746 1745 0
		 1714 1712 1 1693 1747 1 1747 1746 0 1712 1693 1 1694 1748 1 1748 1747 0 1695 1749 1;
	setAttr ".ed[3652:3817]" 1749 1748 0 1705 1750 1 1750 1749 0 1695 1705 1 1704 1751 1
		 1751 1750 0 1705 1704 1 1702 1752 1 1752 1751 0 1704 1702 1 1674 1753 1 1753 1752 0
		 1702 1674 1 1675 1754 1 1754 1753 0 1676 1755 1 1755 1754 0 1720 1755 0 1676 1370 1
		 1757 1913 1 1913 1914 1 1914 1756 1 1167 1758 1 1758 1757 1 1186 1759 1 1759 1758 1
		 1457 1760 1 1760 1759 1 1761 1760 1 1762 1908 1 1908 1909 1 1909 1761 1 1763 1907 1
		 1907 1908 1 1764 1906 1 1906 1907 1 1401 1765 1 1765 1764 1 1766 1765 1 1767 1903 1
		 1903 1904 1 1904 1766 1 1423 1768 1 1768 1767 1 1439 1769 1 1769 1768 1 1440 1770 1
		 1770 1769 1 1771 1770 1 1772 1916 1 1916 1917 1 1917 1771 1 1773 1915 1 1915 1916 1
		 1914 1915 1 1775 1379 1 1380 1774 1 1774 1775 1 1776 1372 1 1775 1776 1 1776 1777 1
		 1777 1933 1 1933 1932 1 1932 1778 1 1932 1931 1 1931 1779 1 1780 1287 1 1779 1780 1
		 1781 1374 1 1780 1781 1 1781 1782 1 1782 1928 1 1928 1927 1 1927 1783 1 1784 1399 1
		 1783 1784 1 1785 1407 1 1784 1785 1 1786 1406 1 1785 1786 1 1786 1787 1 1787 1923 1
		 1923 1922 1 1922 1788 1 1922 1921 1 1921 1789 1 1921 1920 1 1920 1790 1 1920 1919 1
		 1919 1791 1 1791 1774 1 1792 1570 1 1569 1793 1 1793 1792 1 1176 1794 1 1794 1793 1
		 1795 1794 1 1796 1874 1 1874 1873 1 1873 1795 1 1268 1797 1 1797 1796 1 1289 1798 1
		 1798 1797 1 1459 1799 1 1799 1798 1 1800 1799 1 1801 1879 1 1879 1878 1 1878 1800 1
		 1266 1802 1 1802 1801 1 1273 1803 1 1803 1802 1 1274 1804 1 1804 1803 1 1805 1804 1
		 1806 1866 1 1866 1865 1 1865 1805 1 1807 1867 1 1867 1866 1 1808 1868 1 1868 1867 1
		 1809 1869 1 1869 1868 1 1792 1809 1 1810 1522 1 1530 1811 1 1811 1810 1 1812 1811 1
		 1813 1898 1 1898 1899 1 1899 1812 1 1814 1813 1 1815 1896 1 1896 1897 1 1897 1814 1
		 1816 1895 1 1895 1896 1 1558 1817 1 1817 1816 1 1554 1818 1 1818 1817 1 1553 1819 1
		 1819 1818 1 1546 1820 1 1820 1819 1 1545 1821 1 1821 1820 1 1822 1821 1 1823 1888 1
		 1888 1889 1 1889 1822 1 1824 1887 1 1887 1888 1 1825 1886 1 1886 1887 1 1826 1885 1
		 1885 1886 1 1523 1827 1 1827 1826 1 1810 1827 1 1829 1308 1 1309 1828 1 1828 1829 1;
	setAttr ".ed[3818:3983]" 1829 1830 1 1830 1959 1 1959 1958 1 1958 1831 1 1958 1957 1
		 1957 1832 1 1957 1956 1 1956 1833 1 1956 1955 1 1955 1834 1 1835 1489 1 1834 1835 1
		 1836 1490 1 1835 1836 1 1837 1500 1 1836 1837 1 1837 1838 1 1838 1969 1 1969 1968 1
		 1968 1839 1 1968 1967 1 1967 1840 1 1841 1506 1 1840 1841 1 1842 1293 1 1841 1842 1
		 1842 1843 1 1843 1964 1 1964 1963 1 1963 1844 1 1845 1304 1 1844 1845 1 1845 1828 1
		 1847 1306 1 1846 1847 1 1848 1286 1 1847 1848 1 1849 1327 1 1848 1849 1 1849 1850 1
		 1850 1946 1 1946 1945 1 1945 1851 1 1852 1346 1 1851 1852 1 1853 1354 1 1852 1853 1
		 1854 1353 1 1853 1854 1 1854 1855 1 1855 1941 1 1941 1940 1 1940 1856 1 1940 1939 1
		 1939 1857 1 1939 1938 1 1938 1858 1 1938 1937 1 1937 1859 1 1860 1333 1 1859 1860 1
		 1861 1332 1 1860 1861 1 1862 1325 1 1861 1862 1 1862 1863 1 1863 1951 1 1951 1950 1
		 1950 1846 1 1864 1804 1 1866 1705 1 1867 1704 1 1868 1702 1 1792 1870 1 1793 1871 1
		 1794 1872 1 1797 1875 1 1798 1876 1 1799 1877 1 1802 1880 1 1803 1881 1 1883 1810 1
		 1811 1882 1 1884 1827 1 1638 1886 1 1431 1887 1 1370 1888 1 1890 1821 1 1891 1820 1
		 1892 1819 1 1893 1818 1 1894 1817 1 1650 1896 1 1901 1769 1 1770 1900 1 1902 1768 1
		 1905 1765 1 1617 1907 1 1616 1908 1 1910 1760 1 1911 1759 1 1912 1758 1 1712 1914 1
		 1714 1915 1 1715 1916 1 1918 1774 1 1920 1713 1 1921 1719 1 1922 1717 1 1786 1924 1
		 1785 1925 1 1784 1926 1 1781 1929 1 1780 1930 1 1932 1628 1 1776 1934 1 1775 1935 1
		 1936 1860 1 1938 1708 1 1939 1709 1 1940 1710 1 1854 1942 1 1853 1943 1 1852 1944 1
		 1849 1947 1 1848 1948 1 1847 1949 1 1862 1952 1 1861 1953 1 1954 1835 1 1956 1662 1
		 1957 1703 1 1958 1707 1 1829 1960 1 1828 1961 1 1845 1962 1 1842 1965 1 1841 1966 1
		 1968 1644 1 1837 1970 1 1836 1971 1 1384 1972 1 1625 1974 1 1626 1975 1 1977 1363 1
		 1667 1979 1 1633 1982 1 1634 1983 1 1635 1984 1 1986 1389 1 1987 1388 1 1988 1276 1
		 1641 1990 1 1642 1991 1 1993 1297 1 1996 1237 1 1999 1536 1 1652 2001 1 2003 1225 1
		 2004 1205 1 1657 2006 1 1658 2007 1 1659 2008 1 2010 1190 1 2011 1301 1 2012 1170 1;
	setAttr ".ed[3984:4090]" 2013 1171 1 2014 1454 1 1619 2016 1 2018 1408 1 2019 1385 1
		 41 2020 0 40 2021 0 2020 2021 0 39 2022 0 2021 2022 0 38 2023 0 2022 2023 0 37 2024 0
		 2023 2024 0 36 2025 0 2024 2025 0 35 2026 0 2025 2026 0 34 2027 0 2026 2027 0 33 2028 0
		 2027 2028 0 32 2029 0 2028 2029 0 31 2030 0 2029 2030 0 2030 2020 0 2020 2031 0 2021 2031 0
		 2022 2031 0 2023 2031 0 2024 2031 0 2025 2031 0 2026 2031 0 2027 2031 0 2028 2031 0
		 2029 2031 0 2030 2031 0 30 2032 0 29 2033 0 2032 2033 0 28 2034 0 2033 2034 0 27 2035 0
		 2034 2035 0 26 2036 0 2035 2036 0 25 2037 0 2036 2037 0 24 2038 0 2037 2038 0 23 2039 0
		 2038 2039 0 22 2040 0 2039 2040 0 21 2041 0 2040 2041 0 20 2042 0 2041 2042 0 2042 2032 0
		 2032 2043 0 2033 2043 0 2034 2043 0 2035 2043 0 2036 2043 0 2037 2043 0 2038 2043 0
		 2039 2043 0 2040 2043 0 2041 2043 0 2042 2043 0 145 2044 0 144 2044 0 143 2044 0
		 142 2044 0 141 2044 0 140 2044 0 139 2044 0 138 2044 0 152 2044 0 151 2044 0 150 2044 0
		 149 2044 0 173 2044 0 172 2044 0 155 2044 0 156 2044 0 157 2044 0 158 2044 0 159 2044 0
		 160 2044 0 161 2044 0 162 2044 0 164 2044 0 163 2044 0 154 2044 0 153 2044 0 167 2044 0
		 168 2044 0 169 2044 0 171 2044 0 170 2044 0 166 2044 0 165 2044 0 148 2044 0 147 2044 0
		 146 2044 0;
	setAttr -s 2354 ".n";
	setAttr ".n[0:165]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[166:331]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[332:497]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[498:663]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[664:829]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[830:995]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[996:1161]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[1162:1327]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[1328:1493]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[1494:1659]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[1660:1825]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[1826:1991]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[1992:2157]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[2158:2323]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20;
	setAttr ".n[2324:2353]" -type "float3"  1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20
		 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20 1e+20;
	setAttr -s 2050 -ch 8108 ".fc";
	setAttr ".fc[0:499]" -type "polyFaces" 
		f 5 22 23 24 25 26
		f 5 63 64 65 66 67
		f 5 68 69 70 71 72
		f 5 73 74 75 76 77
		f 4 78 79 80 81
		f 4 82 83 84 85
		f 4 86 87 88 89
		f 4 90 91 92 93
		f 4 94 95 96 97
		f 4 -81 98 -83 99
		f 4 100 101 -79 102
		f 4 -85 103 -87 104
		f 4 -89 105 -91 106
		f 4 -93 107 -95 108
		f 4 -97 109 -101 110
		f 4 -100 111 112 113
		f 4 -113 114 -2 115
		f 4 -80 116 117 118
		f 4 -118 119 -13 120
		f 4 -105 121 122 123
		f 4 -123 124 -4 125
		f 4 -84 126 127 128
		f 4 -128 129 -22 130
		f 4 -107 131 132 133
		f 4 -133 134 -6 135
		f 4 -88 136 137 138
		f 4 -138 139 -20 140
		f 4 -109 141 142 143
		f 4 -143 144 -8 145
		f 4 -92 146 147 148
		f 4 -148 149 -18 150
		f 4 -111 151 152 153
		f 4 -153 154 -10 155
		f 4 -96 156 157 158
		f 4 -158 159 -16 160
		f 4 -103 161 162 -152
		f 4 -163 163 -11 -155
		f 4 -102 164 165 -117
		f 4 -166 166 -14 -120
		f 4 -82 -114 167 -162
		f 4 -168 -116 -1 -164
		f 4 -99 -119 168 -127
		f 4 -169 -121 -12 -130
		f 4 -86 -124 169 -112
		f 4 -170 -126 -3 -115
		f 4 -104 -129 170 -137
		f 4 -171 -131 -21 -140
		f 4 -90 -134 171 -122
		f 4 -172 -136 -5 -125
		f 4 -106 -139 172 -147
		f 4 -173 -141 -19 -150
		f 4 -94 -144 173 -132
		f 4 -174 -146 -7 -135
		f 4 -108 -149 174 -157
		f 4 -175 -151 -17 -160
		f 4 -98 -154 175 -142
		f 4 -176 -156 -9 -145
		f 4 -110 -159 176 -165
		f 4 -177 -161 -15 -167
		f 4 211 212 213 214
		f 4 215 216 217 218
		f 4 219 220 221 222
		f 4 223 224 225 226
		f 4 227 228 229 230
		f 4 231 232 233 234
		f 4 235 236 -216 237
		f 4 238 239 240 241
		f 4 242 243 244 245
		f 4 246 247 -212 248
		f 4 249 250 -224 251
		f 4 -222 252 253 254
		f 4 -218 255 256 257
		f 4 258 259 -232 260
		f 4 -230 261 262 263
		f 4 264 265 -236 266
		f 4 -245 267 268 269
		f 4 270 271 -247 272
		f 4 -257 273 274 275
		f 4 276 277 -259 278
		f 4 279 280 281 282
		f 4 -254 283 -250 284
		f 4 -269 285 286 287
		f 4 288 289 -280 290
		f 4 291 292 -271 293
		f 4 -263 294 -265 295
		f 4 296 297 298 299
		f 4 -275 300 301 302
		f 4 -214 303 -277 304
		f 4 -282 305 -297 306
		f 4 -226 307 -239 308
		f 4 -287 309 -220 310
		f 4 -234 311 -289 312
		f 4 -299 313 -228 314
		f 4 -241 315 -292 316
		f 4 -302 317 -243 318
		f 4 319 320 321 322
		f 4 323 324 325 326
		f 4 327 328 329 330
		f 4 331 332 333 334
		f 4 335 336 337 338
		f 4 -338 339 340 341
		f 4 342 343 344 345
		f 4 346 347 348 349
		f 4 350 351 352 353
		f 4 -345 354 355 356
		f 4 -353 357 358 359
		f 4 360 361 362 363
		f 4 -359 364 -347 365
		f 4 -334 366 367 368
		f 4 369 370 -324 371
		f 4 372 373 374 375
		f 4 -375 376 -343 377
		f 4 378 379 -370 380
		f 4 -356 381 -351 382
		f 4 -368 383 384 385
		f 4 386 387 -379 388
		f 4 389 390 -361 391
		f 4 -330 392 -332 393
		f 4 394 395 -387 396
		f 4 -349 397 398 399
		f 4 400 401 -373 402
		f 4 403 404 -395 405
		f 4 -363 406 407 408
		f 4 -341 409 410 411
		f 4 412 413 -404 414
		f 4 -408 415 416 417
		f 4 -399 418 -390 419
		f 4 -385 420 -413 421
		f 4 -417 422 423 424
		f 4 -326 425 -401 426
		f 4 -424 427 -336 428
		f 4 -411 429 -328 430
		f 4 431 -46 432 -318
		f 4 433 -34 434 -316
		f 4 435 -56 436 -314
		f 4 437 -61 438 -312
		f 4 439 -42 440 -310
		f 4 441 -36 442 -308
		f 4 443 -58 444 -306
		f 4 445 -29 446 -304
		f 4 447 -47 -432 -301
		f 4 -445 -57 -436 -298
		f 4 448 -53 449 -295
		f 4 -435 -33 450 -293
		f 4 -439 -60 451 -290
		f 4 452 -43 -440 -286
		f 4 453 -39 454 -284
		f 4 -452 -59 -444 -281
		f 4 -447 -28 455 -278
		f 4 456 -48 -448 -274
		f 4 -451 -32 457 -272
		f 4 458 -44 -453 -268
		f 4 -450 -52 459 -266
		f 4 460 -54 -449 -262
		f 4 -456 -63 461 -260
		f 4 462 -49 -457 -256
		f 4 463 -40 -454 -253
		f 4 -455 -38 464 -251
		f 4 -458 -31 465 -248
		f 4 -433 -45 -459 -244
		f 4 -443 -35 -434 -240
		f 4 -460 -51 466 -237
		f 4 -462 -62 -438 -233
		f 4 -437 -55 -461 -229
		f 4 -465 -37 -442 -225
		f 4 -441 -41 -464 -221
		f 4 -467 -50 -463 -217
		f 4 467 -327 468 469
		f 4 470 -331 471 472
		f 4 473 -335 474 475
		f 4 476 -339 477 478
		f 4 -478 -342 479 480
		f 4 481 -346 482 483
		f 4 484 -350 485 486
		f 4 487 -354 488 489
		f 4 -483 -357 490 491
		f 4 -489 -360 492 493
		f 4 494 -364 495 496
		f 4 -493 -366 -485 497
		f 4 -475 -369 498 499
		f 4 500 -372 -468 501
		f 4 502 -376 503 504
		f 4 -504 -378 -482 505
		f 4 506 -381 -501 507
		f 4 -491 -383 -488 508
		f 4 -499 -386 509 510
		f 4 511 -389 -507 512
		f 4 513 -392 -495 514
		f 4 -472 -394 -474 515
		f 4 516 -397 -512 517
		f 4 -486 -400 518 519
		f 4 520 -403 -503 521
		f 4 522 -406 -517 523
		f 4 -496 -409 524 525
		f 4 -480 -412 526 527
		f 4 528 -415 -523 529
		f 4 -525 -418 530 531
		f 4 -519 -420 -514 532
		f 4 -510 -422 -529 533
		f 4 -531 -425 534 535
		f 4 -469 -427 -521 536
		f 4 -535 -429 -477 537
		f 4 538 539 540 -430
		f 4 541 -242 542 543
		f 4 544 545 -543 -317
		f 4 546 547 -545 -294
		f 4 548 549 -547 -273
		f 4 550 551 -549 -249
		f 4 552 553 -551 -215
		f 4 554 555 -553 -305
		f 4 556 557 -555 -279
		f 4 558 559 -557 -261
		f 4 560 561 -559 -235
		f 4 562 563 -561 -313
		f 4 564 565 -563 -291
		f 4 566 -285 567 568
		f 4 569 570 -568 -252
		f 4 571 572 -570 -227
		f 4 -542 573 -572 -309
		f 4 574 -296 575 576
		f 4 577 578 -576 -267
		f 4 579 580 -578 -238
		f 4 581 582 583 -223
		f 4 -584 584 585 -311
		f 4 -586 586 587 -288
		f 4 -588 588 589 -270
		f 4 -590 590 591 -246
		f 4 -592 592 593 -319
		f 4 -594 594 595 -303
		f 4 -596 596 597 -276
		f 4 -598 598 599 -258
		f 4 -600 600 -580 -219
		f 4 601 602 603 -307
		f 4 -604 604 -565 -283
		f 4 -575 605 606 -264
		f 4 -607 607 608 -231
		f 4 -609 609 610 -315
		f 4 -602 -300 -611 611
		f 4 -567 -540 -582 -255
		f 4 612 -589 613 -428
		f 4 -527 -431 -471 614
		f 4 615 -562 616 -426
		f 4 617 -591 -613 -423
		f 4 618 -546 619 -421
		f 4 620 -601 621 -419
		f 4 622 -593 -618 -416
		f 4 -620 -548 623 -414
		f 4 624 -583 -539 -410
		f 4 625 -595 -623 -407
		f 4 -624 -550 626 -405
		f 4 -617 -564 627 -402
		f 4 628 -581 -621 -398
		f 4 -627 -552 629 -396
		f 4 630 -571 631 -393
		f 4 -622 -599 632 -391
		f 4 -630 -554 633 -388
		f 4 634 -544 -619 -384
		f 4 635 -610 636 -382
		f 4 -634 -556 637 -380
		f 4 638 -605 639 -377
		f 4 -628 -566 -639 -374
		f 4 -638 -558 640 -371
		f 4 641 -574 -635 -367
		f 4 642 -577 643 -365
		f 4 -633 -597 -626 -362
		f 4 644 -606 -643 -358
		f 4 645 -612 -636 -355
		f 4 -637 -608 -645 -352
		f 4 -644 -579 -629 -348
		f 4 -640 -603 -646 -344
		f 4 646 -585 -625 -340
		f 4 -466 -30 -446 -213
		f 4 -614 -587 -647 -337
		f 4 -632 -573 -642 -333
		f 4 -541 -569 -631 -329
		f 4 647 -615 648 649
		f 4 650 -520 651 652
		f 4 653 -538 654 655
		f 4 656 -513 657 658
		f 4 659 -536 -654 660
		f 4 -658 -508 663 664
		f 4 665 -532 -660 666
		f 4 -664 -502 667 668
		f 4 669 -526 -666 670
		f 4 -668 -470 671 672
		f 4 673 -497 -670 674
		f 4 -672 -537 675 676
		f 4 677 -515 -674 678
		f 4 -676 -522 679 680
		f 4 -652 -533 -678 681
		f 4 -680 -505 682 683
		f 4 -649 -473 684 685
		f 4 686 -484 687 688
		f 4 -685 -516 689 690
		f 4 -683 -506 -687 691
		f 4 692 -511 693 694
		f 4 -690 -476 695 696
		f 4 697 -494 698 699
		f 4 -694 -534 700 701
		f 4 702 -490 -698 703
		f 4 -696 -500 -693 704
		f 4 705 -528 -648 706
		f 4 -701 -530 707 708
		f 4 709 -509 -703 710
		f 4 -699 -498 711 712
		f 4 713 -481 -706 714
		f 4 -708 -524 715 716
		f 4 -688 -492 -710 717
		f 4 -712 -487 -651 718
		f 4 -655 -479 -714 719
		f 4 -641 -560 -616 -325
		f 4 720 -650 721 722
		f 4 723 -697 724 725
		f 4 726 -669 727 728
		f 4 729 -667 730 731
		f 4 732 -695 733 734
		f 4 735 -713 736 737
		f 4 -734 -702 738 739
		f 4 -725 -705 -733 740
		f 4 -737 -719 741 742
		f 4 -728 -673 743 744
		f 4 -731 -661 745 746
		f 4 -739 -709 747 748
		f 4 -742 -653 749 750
		f 4 -744 -677 751 752
		f 4 -746 -656 753 754
		f 4 -748 -717 755 756
		f 4 -750 -682 757 758
		f 4 -752 -681 759 -72
		f 4 760 -718 761 762
		f 4 -762 -711 763 764
		f 3 -27 -182 765
		f 3 766 -68 -199
		f 4 767 768 -767 -196
		f 4 769 770 -768 -193
		f 4 771 772 -766 -209
		f 4 773 774 -772 -206
		f 4 775 776 -774 -203
		f 4 777 778 -776 -200
		f 4 779 780 -778 -197
		f 4 781 782 -780 -194
		f 4 783 784 -782 -191
		f 4 785 786 -784 -188
		f 4 787 788 -786 -185
		f 4 789 790 -788 -183
		f 4 791 792 -790 -180
		f 4 793 794 -792 -178
		f 4 795 796 -794 -662
		f 4 797 798 -796 -210
		f 4 799 800 -798 -207
		f 4 801 802 -800 -204
		f 4 803 804 -802 -201
		f 4 805 806 -804 -198
		f 4 807 808 -806 -195
		f 4 809 810 -808 -192
		f 4 811 812 -810 -189
		f 4 813 814 -812 -186
		f 4 815 816 -814 -184
		f 4 817 818 -816 -181
		f 4 819 820 -818 -179
		f 4 821 822 -820 -663
		f 4 823 824 -822 -211
		f 4 825 826 -824 -208
		f 4 827 828 -826 -205
		f 4 -66 829 -828 -202
		f 4 830 831 -64 -769
		f 4 832 833 -831 -771
		f 4 834 835 -833 836
		f 4 837 -837 -770 -190
		f 4 -25 838 -838 -187
		f 4 839 840 -23 -773
		f 4 841 842 -840 -775
		f 4 843 844 -842 -777
		f 4 845 846 -844 -779
		f 4 847 848 -846 -781
		f 4 849 850 -848 -783
		f 4 851 852 -850 -785
		f 4 853 854 -852 -787
		f 4 855 856 -854 -789
		f 4 857 858 -856 -791
		f 4 859 860 -858 -793
		f 4 861 862 -860 -795
		f 4 863 864 -862 -797
		f 4 865 866 -864 -799
		f 4 867 868 -866 -801
		f 4 869 870 -868 -803
		f 4 871 872 -870 -805
		f 4 873 874 -872 -807
		f 4 875 876 -874 -809
		f 4 877 878 -876 -811
		f 4 879 880 -878 -813
		f 4 881 882 -880 -815
		f 4 883 884 -882 -817
		f 4 885 886 -884 -819
		f 4 887 888 -886 -821
		f 4 889 890 -888 -823
		f 4 891 892 -890 -825
		f 4 893 894 -892 -827
		f 4 895 896 -894 -829
		f 4 897 898 -896 -830
		f 4 899 900 -898 -65
		f 4 901 902 -900 -832
		f 4 903 904 -902 -834
		f 4 905 906 -835 -839
		f 4 907 908 -906 -24
		f 4 909 910 -908 -841
		f 4 911 912 -910 -843
		f 4 913 914 -912 -845
		f 4 915 916 -914 -847
		f 4 917 918 -916 -849
		f 4 919 920 -918 -851
		f 4 921 922 -920 -853
		f 4 923 924 -922 -855
		f 4 925 926 -924 -857
		f 4 927 928 -926 -859
		f 4 929 930 -928 -861
		f 4 931 932 -930 -863
		f 4 933 934 -932 -865
		f 4 935 936 -934 -867
		f 4 937 938 -936 -869
		f 4 939 940 -938 -871
		f 4 941 942 -940 -873
		f 4 943 944 -942 -875
		f 4 945 946 -944 -877
		f 4 947 948 -946 -879
		f 4 949 950 -948 -881
		f 4 951 952 -950 -883
		f 4 953 954 -952 -885
		f 4 955 956 -954 -887
		f 4 957 958 -956 -889
		f 4 959 960 -958 -891
		f 4 961 962 -960 -893
		f 4 963 964 -962 -895
		f 4 965 966 -964 -897
		f 4 967 968 -966 -899
		f 4 969 970 -968 -901
		f 4 971 972 -970 -903
		f 4 973 974 -972 -905
		f 4 975 976 -974 977
		f 4 978 -978 -904 -836
		f 4 979 980 -979 -907
		f 4 981 982 -980 -909
		f 4 983 984 -982 -911
		f 4 985 986 -984 -913
		f 4 987 988 -986 -915
		f 4 989 990 -988 -917
		f 4 991 992 -990 -919
		f 4 993 994 -992 -921
		f 4 995 996 -994 -923
		f 4 997 998 -996 -925
		f 4 999 1000 -998 -927
		f 4 1001 1002 -1000 -929
		f 4 1003 1004 -1002 -931
		f 4 1005 1006 -1004 -933
		f 4 1007 1008 -1006 -935
		f 4 1009 1010 -1008 -937
		f 4 1011 1012 -1010 -939
		f 4 1013 1014 -1012 -941
		f 4 1015 1016 -1014 -943
		f 4 1017 1018 -1016 -945
		f 4 1019 1020 -1018 -947
		f 4 1021 1022 -1020 -949
		f 4 1023 1024 -1022 -951
		f 4 1025 1026 -1024 -953
		f 4 1027 1028 -1026 -955
		f 4 1029 1030 -1028 -957
		f 4 1031 1032 -1030 -959
		f 4 1033 1034 -1032 -961
		f 4 1035 1036 -1034 -963
		f 4 1037 1038 -1036 -965
		f 4 1039 1040 -1038 -967
		f 4 1041 1042 -1040 -969
		f 4 1043 1044 -1042 -971
		f 4 1045 1046 -1044 -973
		f 4 1047 1048 -1046 -975
		f 4 1049 1050 -976 -981
		f 4 1051 1052 -1050 -983
		f 4 1053 1054 -1052 -985
		f 4 1055 1056 -1054 -987
		f 4 1057 1058 -1056 -989
		f 4 1059 1060 -1058 -991
		f 4 1061 1062 -1060 -993
		f 4 1063 1064 -1062 -995
		f 4 1065 1066 -1064 -997
		f 4 1067 1068 -1066 -999
		f 4 1069 1070 -1068 -1001
		f 4 1071 1072 -1070 -1003
		f 4 1073 1074 -1072 -1005
		f 4 1075 1076 -1074 -1007
		f 4 1077 1078 -1076 -1009
		f 4 1079 1080 -1078 -1011
		f 4 1081 1082 -1080 -1013
		f 4 1083 1084 -1082 -1015
		f 4 1085 1086 -1084 -1017
		f 4 1087 1088 -1086 -1019
		f 4 1089 1090 -1088 -1021
		f 4 1091 1092 -1090 -1023
		f 4 1093 1094 -1092 -1025
		f 4 1095 1096 -1094 -1027
		f 4 1097 1098 -1096 -1029;
	setAttr ".fc[500:999]"
		f 4 1099 1100 -1098 -1031
		f 4 1101 1102 -1100 -1033
		f 4 1103 1104 -1102 -1035
		f 4 1105 1106 -1104 -1037
		f 4 1107 1108 -1106 -1039
		f 4 1109 1110 -1108 -1041
		f 4 1111 1112 -1110 -1043
		f 4 1113 1114 -1112 -1045
		f 4 1115 1116 -1114 -1047
		f 4 1117 1118 -1116 -1049
		f 4 1119 1120 -1118 1121
		f 4 1122 -1122 -1048 -977
		f 4 1123 1124 -1123 -1051
		f 4 1125 1126 -1124 -1053
		f 4 1127 1128 -1126 -1055
		f 4 1129 1130 -1128 -1057
		f 4 1131 1132 -1130 -1059
		f 4 1133 1134 -1132 -1061
		f 4 1135 1136 -1134 -1063
		f 4 1137 1138 -1136 -1065
		f 4 1139 1140 -1138 -1067
		f 4 1141 1142 -1140 -1069
		f 4 1143 1144 -1142 -1071
		f 4 1145 1146 -1144 -1073
		f 4 1147 1148 -1146 -1075
		f 4 1149 1150 -1148 -1077
		f 4 1151 1152 -1150 -1079
		f 4 1153 1154 -1152 -1081
		f 4 1155 1156 -1154 -1083
		f 4 1157 1158 -1156 -1085
		f 4 1159 1160 -1158 -1087
		f 4 1161 1162 -1160 -1089
		f 4 1163 1164 -1162 -1091
		f 4 1165 1166 -1164 -1093
		f 4 1167 1168 -1166 -1095
		f 4 1169 1170 -1168 -1097
		f 4 1171 1172 -1170 -1099
		f 4 1173 1174 -1172 -1101
		f 4 1175 1176 -1174 -1103
		f 4 1177 1178 -1176 -1105
		f 4 1179 1180 -1178 -1107
		f 4 1181 1182 -1180 -1109
		f 4 1183 1184 -1182 -1111
		f 4 1185 1186 -1184 -1113
		f 4 1187 1188 -1186 -1115
		f 4 1189 1190 -1188 -1117
		f 4 1191 1192 -1190 -1119
		f 4 1193 1194 -1120 -1125
		f 4 1195 1196 -1194 -1127
		f 4 1197 1198 -1196 -1129
		f 4 1199 1200 -1198 -1131
		f 4 1201 1202 -1200 -1133
		f 4 1203 1204 -1202 -1135
		f 4 1205 1206 -1204 -1137
		f 4 1207 1208 -1206 -1139
		f 4 1209 1210 -1208 -1141
		f 4 1211 1212 -1210 -1143
		f 4 1213 1214 -1212 -1145
		f 4 1215 1216 -1214 -1147
		f 4 1217 1218 -1216 -1149
		f 4 1219 1220 -1218 -1151
		f 4 1221 1222 -1220 -1153
		f 4 1223 1224 -1222 -1155
		f 4 1225 1226 -1224 -1157
		f 4 1227 1228 -1226 -1159
		f 4 1229 1230 -1228 -1161
		f 4 1231 1232 -1230 -1163
		f 4 1233 1234 -1232 -1165
		f 4 1235 1236 -1234 -1167
		f 4 1237 1238 -1236 -1169
		f 4 1239 1240 -1238 -1171
		f 4 1241 1242 -1240 -1173
		f 4 1243 1244 -1242 -1175
		f 4 1245 1246 -1244 -1177
		f 4 1247 1248 -1246 -1179
		f 4 1249 1250 -1248 -1181
		f 4 1251 1252 -1250 -1183
		f 4 1253 1254 -1252 -1185
		f 4 1255 1256 -1254 -1187
		f 4 1257 1258 -1256 -1189
		f 4 1259 1260 -1258 -1191
		f 4 1261 1262 -1260 -1193
		f 4 1263 1264 -1262 1265
		f 4 1266 -1266 -1192 -1121
		f 4 1267 1268 -1267 -1195
		f 4 1269 1270 -1268 -1197
		f 4 1271 1272 -1270 -1199
		f 4 1273 1274 -1272 -1201
		f 4 1275 1276 -1274 -1203
		f 4 1277 1278 -1276 -1205
		f 4 1279 1280 -1278 -1207
		f 4 1281 1282 -1280 -1209
		f 4 1283 1284 -1282 -1211
		f 4 1285 1286 -1284 -1213
		f 4 1287 1288 -1286 -1215
		f 4 1289 1290 -1288 -1217
		f 4 1291 1292 -1290 -1219
		f 4 1293 1294 -1292 -1221
		f 4 1295 1296 -1294 -1223
		f 4 1297 1298 -1296 -1225
		f 4 1299 1300 -1298 -1227
		f 4 1301 1302 -1300 -1229
		f 4 1303 1304 -1302 -1231
		f 4 1305 1306 -1304 -1233
		f 4 1307 1308 -1306 -1235
		f 4 1309 1310 -1308 -1237
		f 4 1311 1312 -1310 -1239
		f 4 1313 1314 -1312 -1241
		f 4 1315 1316 -1314 -1243
		f 4 1317 1318 -1316 -1245
		f 4 1319 1320 -1318 -1247
		f 4 1321 1322 -1320 -1249
		f 4 1323 1324 -1322 -1251
		f 4 1325 1326 -1324 -1253
		f 4 1327 1328 -1326 -1255
		f 4 1329 1330 -1328 -1257
		f 4 1331 1332 -1330 -1259
		f 4 1333 1334 -1332 -1261
		f 4 1335 1336 -1334 -1263
		f 4 1337 1338 -1264 -1269
		f 4 1339 1340 -1338 -1271
		f 4 1341 1342 -1340 -1273
		f 4 1343 1344 -1342 -1275
		f 4 1345 1346 -1344 -1277
		f 4 1347 1348 -1346 -1279
		f 4 1349 1350 -1348 -1281
		f 4 1351 1352 -1350 -1283
		f 4 1353 1354 -1352 -1285
		f 4 1355 1356 -1354 -1287
		f 4 1357 1358 -1356 -1289
		f 4 1359 1360 -1358 -1291
		f 4 1361 1362 -1360 -1293
		f 4 1363 1364 -1362 -1295
		f 4 1365 1366 -1364 -1297
		f 4 1367 1368 -1366 -1299
		f 4 1369 1370 -1368 -1301
		f 4 1371 1372 -1370 -1303
		f 4 1373 1374 -1372 -1305
		f 4 1375 1376 -1374 -1307
		f 4 1377 1378 -1376 -1309
		f 4 1379 1380 -1378 -1311
		f 4 1381 1382 -1380 -1313
		f 4 1383 1384 -1382 -1315
		f 4 1385 1386 -1384 -1317
		f 4 1387 1388 -1386 -1319
		f 4 1389 1390 -1388 -1321
		f 4 1391 1392 -1390 -1323
		f 4 1393 1394 -1392 -1325
		f 4 1395 1396 -1394 -1327
		f 4 1397 1398 -1396 -1329
		f 4 1399 1400 -1398 -1331
		f 4 1401 1402 -1400 -1333
		f 4 1403 1404 -1402 -1335
		f 4 1405 1406 -1404 -1337
		f 4 1407 1408 -1406 1409
		f 4 1410 -1410 -1336 -1265
		f 4 1411 1412 -1411 -1339
		f 4 1413 1414 -1412 -1341
		f 4 1415 1416 -1414 -1343
		f 4 1417 1418 -1416 -1345
		f 4 1419 1420 -1418 -1347
		f 4 1421 1422 -1420 -1349
		f 4 1423 1424 -1422 -1351
		f 4 1425 1426 -1424 -1353
		f 4 1427 1428 -1426 -1355
		f 4 1429 1430 -1428 -1357
		f 4 1431 1432 -1430 -1359
		f 4 1433 1434 -1432 -1361
		f 4 1435 1436 -1434 -1363
		f 4 1437 1438 -1436 -1365
		f 4 1439 1440 -1438 -1367
		f 4 1441 1442 -1440 -1369
		f 4 1443 1444 -1442 -1371
		f 4 1445 1446 -1444 -1373
		f 4 1447 1448 -1446 -1375
		f 4 1449 1450 -1448 -1377
		f 4 1451 1452 -1450 -1379
		f 4 1453 1454 -1452 -1381
		f 4 1455 1456 -1454 -1383
		f 4 1457 1458 -1456 -1385
		f 4 1459 1460 -1458 -1387
		f 4 1461 1462 -1460 -1389
		f 4 1463 1464 -1462 -1391
		f 4 1465 1466 -1464 -1393
		f 4 1467 1468 -1466 -1395
		f 4 1469 1470 -1468 -1397
		f 4 1471 1472 -1470 -1399
		f 4 1473 1474 -1472 -1401
		f 4 1475 1476 -1474 -1403
		f 4 1477 1478 -1476 -1405
		f 4 1479 1480 -1478 -1407
		f 4 1481 1482 -1408 -1413
		f 4 1483 1484 -1482 -1415
		f 4 1485 1486 -1484 -1417
		f 4 1487 1488 -1486 -1419
		f 4 1489 1490 -1488 -1421
		f 4 1491 1492 -1490 -1423
		f 4 1493 1494 -1492 -1425
		f 4 1495 1496 -1494 -1427
		f 4 1497 1498 -1496 -1429
		f 4 1499 1500 -1498 -1431
		f 4 1501 1502 -1500 -1433
		f 4 1503 1504 -1502 -1435
		f 4 1505 1506 -1504 -1437
		f 4 1507 1508 -1506 -1439
		f 4 1509 1510 -1508 -1441
		f 4 1511 1512 -1510 -1443
		f 4 1513 1514 -1512 -1445
		f 4 1515 1516 -1514 -1447
		f 4 1517 1518 -1516 -1449
		f 4 1519 1520 -1518 -1451
		f 4 1521 1522 -1520 -1453
		f 4 1523 1524 -1522 -1455
		f 4 1525 1526 -1524 -1457
		f 4 1527 1528 -1526 -1459
		f 4 1529 1530 -1528 -1461
		f 4 1531 1532 -1530 -1463
		f 4 1533 1534 -1532 -1465
		f 4 1535 1536 -1534 -1467
		f 4 1537 1538 -1536 -1469
		f 4 1539 1540 -1538 -1471
		f 4 1541 1542 -1540 -1473
		f 4 1543 1544 -1542 -1475
		f 4 1545 1546 -1544 -1477
		f 4 1547 1548 -1546 -1479
		f 4 1549 1550 -1548 -1481
		f 4 1551 1552 -1550 1553
		f 4 1554 -1554 -1480 -1409
		f 4 1555 1556 -1555 -1483
		f 4 1557 1558 -1556 -1485
		f 4 1559 1560 -1558 -1487
		f 4 1561 1562 -1560 -1489
		f 4 1563 1564 -1562 -1491
		f 4 1565 1566 -1564 -1493
		f 4 1567 1568 -1566 -1495
		f 4 1569 1570 -1568 -1497
		f 4 1571 1572 -1570 -1499
		f 4 1573 1574 -1572 -1501
		f 4 1575 1576 -1574 -1503
		f 4 1577 1578 -1576 -1505
		f 4 1579 1580 -1578 -1507
		f 4 1581 1582 -1580 -1509
		f 4 1583 1584 -1582 -1511
		f 4 1585 1586 -1584 -1513
		f 4 1587 1588 -1586 -1515
		f 4 1589 1590 -1588 -1517
		f 4 1591 1592 -1590 -1519
		f 4 1593 1594 -1592 -1521
		f 4 1595 1596 -1594 -1523
		f 4 1597 1598 -1596 -1525
		f 4 1599 1600 -1598 -1527
		f 4 1601 1602 -1600 -1529
		f 4 1603 1604 -1602 -1531
		f 4 1605 1606 -1604 -1533
		f 4 1607 1608 -1606 -1535
		f 4 1609 1610 -1608 -1537
		f 4 1611 1612 -1610 -1539
		f 4 1613 1614 -1612 -1541
		f 4 1615 1616 -1614 -1543
		f 4 1617 1618 -1616 -1545
		f 4 1619 1620 -1618 -1547
		f 4 1621 1622 -1620 -1549
		f 4 1623 1624 -1622 -1551
		f 4 1625 1626 -1552 -1557
		f 4 1627 1628 -1626 -1559
		f 4 1629 1630 -1628 -1561
		f 4 1631 1632 -1630 -1563
		f 4 1633 1634 -1632 -1565
		f 4 1635 1636 -1634 -1567
		f 4 1637 1638 -1636 -1569
		f 4 1639 1640 -1638 -1571
		f 4 1641 1642 -1640 -1573
		f 4 1643 1644 -1642 -1575
		f 4 1645 1646 -1644 -1577
		f 4 1647 1648 -1646 -1579
		f 4 1649 1650 -1648 -1581
		f 4 1651 1652 -1650 -1583
		f 4 1653 1654 -1652 -1585
		f 4 1655 1656 -1654 -1587
		f 4 1657 1658 -1656 -1589
		f 4 1659 1660 -1658 -1591
		f 4 1661 1662 -1660 -1593
		f 4 1663 1664 -1662 -1595
		f 4 1665 1666 -1664 -1597
		f 4 1667 1668 -1666 -1599
		f 4 1669 1670 -1668 -1601
		f 4 1671 1672 -1670 -1603
		f 4 1673 1674 -1672 -1605
		f 4 1675 1676 -1674 -1607
		f 4 1677 1678 -1676 -1609
		f 4 1679 1680 -1678 -1611
		f 4 1681 1682 -1680 -1613
		f 4 1683 1684 -1682 -1615
		f 4 1685 1686 -1684 -1617
		f 4 1687 1688 -1686 -1619
		f 4 1689 1690 -1688 -1621
		f 4 1691 1692 -1690 -1623
		f 4 1693 1694 -1692 -1625
		f 4 1695 1696 -1694 1697
		f 4 1698 -1698 -1624 -1553
		f 4 1699 1700 -1699 -1627
		f 4 1701 1702 -1700 -1629
		f 4 1703 1704 -1702 -1631
		f 4 1705 1706 -1704 -1633
		f 4 1707 1708 -1706 -1635
		f 4 1709 1710 -1708 -1637
		f 4 1711 1712 -1710 -1639
		f 4 1713 1714 -1712 -1641
		f 4 1715 1716 -1714 -1643
		f 4 1717 1718 -1716 -1645
		f 4 1719 1720 -1718 -1647
		f 4 1721 1722 -1720 -1649
		f 4 1723 1724 -1722 -1651
		f 4 1725 1726 -1724 -1653
		f 4 1727 1728 -1726 -1655
		f 4 1729 1730 -1728 -1657
		f 4 1731 1732 -1730 -1659
		f 4 1733 1734 -1732 -1661
		f 4 1735 1736 -1734 -1663
		f 4 1737 1738 -1736 -1665
		f 4 1739 1740 -1738 -1667
		f 4 1741 1742 -1740 -1669
		f 4 1743 1744 -1742 -1671
		f 4 1745 1746 -1744 -1673
		f 4 1747 1748 -1746 -1675
		f 4 1749 1750 -1748 -1677
		f 4 1751 1752 -1750 -1679
		f 4 1753 1754 -1752 -1681
		f 4 1755 1756 -1754 -1683
		f 4 1757 1758 -1756 -1685
		f 4 1759 1760 -1758 -1687
		f 4 1761 1762 -1760 -1689
		f 4 1763 1764 -1762 -1691
		f 4 1765 1766 -1764 -1693
		f 4 1767 1768 -1766 -1695
		f 4 1769 1770 -1696 -1701
		f 4 1771 1772 -1770 -1703
		f 4 1773 1774 -1772 -1705
		f 4 1775 1776 -1774 -1707
		f 4 1777 1778 -1776 -1709
		f 4 1779 1780 -1778 -1711
		f 4 1781 1782 -1780 -1713
		f 4 1783 1784 -1782 -1715
		f 4 1785 1786 -1784 -1717
		f 4 1787 1788 -1786 -1719
		f 4 1789 1790 -1788 -1721
		f 4 1791 1792 -1790 -1723
		f 4 1793 1794 -1792 -1725
		f 4 1795 1796 -1794 -1727
		f 4 1797 1798 -1796 -1729
		f 4 1799 1800 -1798 -1731
		f 4 1801 1802 -1800 -1733
		f 4 1803 1804 -1802 -1735
		f 4 1805 1806 -1804 -1737
		f 4 1807 1808 -1806 -1739
		f 4 1809 1810 -1808 -1741
		f 4 1811 1812 -1810 -1743
		f 4 1813 1814 -1812 -1745
		f 4 1815 1816 -1814 -1747
		f 4 1817 1818 -1816 -1749
		f 4 1819 1820 -1818 -1751
		f 4 1821 1822 -1820 -1753
		f 4 1823 1824 -1822 -1755
		f 4 1825 1826 -1824 -1757
		f 4 1827 1828 -1826 -1759
		f 4 1829 1830 -1828 -1761
		f 4 1831 1832 -1830 -1763
		f 4 1833 1834 -1832 -1765
		f 4 1835 1836 -1834 -1767
		f 4 1837 1838 -1836 -1769
		f 4 1839 1840 -1838 1841
		f 4 1842 -1842 -1768 -1697
		f 4 1843 1844 -1843 -1771
		f 4 1845 1846 -1844 -1773
		f 4 1847 1848 -1846 -1775
		f 4 1849 1850 -1848 -1777
		f 4 1851 1852 -1850 -1779
		f 4 1853 1854 -1852 -1781
		f 4 1855 1856 -1854 -1783
		f 4 1857 1858 -1856 -1785
		f 4 1859 1860 -1858 -1787
		f 4 1861 1862 -1860 -1789
		f 4 1863 1864 -1862 -1791
		f 4 1865 1866 -1864 -1793
		f 4 1867 1868 -1866 -1795
		f 4 1869 1870 -1868 -1797
		f 4 1871 1872 -1870 -1799
		f 4 1873 1874 -1872 -1801
		f 4 1875 1876 -1874 -1803
		f 4 1877 1878 -1876 -1805
		f 4 1879 1880 -1878 -1807
		f 4 1881 1882 -1880 -1809
		f 4 1883 1884 -1882 -1811
		f 4 1885 1886 -1884 -1813
		f 4 1887 1888 -1886 -1815
		f 4 1889 1890 -1888 -1817
		f 4 1891 1892 -1890 -1819
		f 4 1893 1894 -1892 -1821
		f 4 1895 1896 -1894 -1823
		f 4 1897 1898 -1896 -1825
		f 4 1899 1900 -1898 -1827
		f 4 1901 1902 -1900 -1829
		f 4 1903 1904 -1902 -1831
		f 4 1905 1906 -1904 -1833
		f 4 1907 1908 -1906 -1835
		f 4 1909 1910 -1908 -1837
		f 4 1911 1912 -1910 -1839
		f 4 1913 1914 -1840 -1845
		f 4 1915 1916 -1914 -1847
		f 4 1917 1918 -1916 -1849
		f 4 1919 1920 -1918 -1851
		f 4 1921 1922 -1920 -1853
		f 4 1923 1924 -1922 -1855
		f 4 1925 1926 -1924 -1857
		f 4 1927 1928 -1926 -1859
		f 4 1929 1930 -1928 -1861
		f 4 1931 1932 -1930 -1863
		f 4 1933 1934 -1932 -1865
		f 4 1935 1936 -1934 -1867
		f 4 1937 1938 -1936 -1869
		f 4 1939 1940 -1938 -1871
		f 4 1941 1942 -1940 -1873
		f 4 1943 1944 -1942 -1875
		f 4 1945 1946 -1944 -1877
		f 4 1947 1948 -1946 -1879
		f 4 1949 1950 -1948 -1881
		f 4 1951 1952 -1950 -1883
		f 4 1953 1954 -1952 -1885
		f 4 1955 1956 -1954 -1887
		f 4 1957 1958 -1956 -1889
		f 4 1959 1960 -1958 -1891
		f 4 1961 1962 -1960 -1893
		f 4 1963 1964 -1962 -1895
		f 4 1965 1966 -1964 -1897
		f 4 1967 1968 -1966 -1899
		f 4 1969 1970 -1968 -1901
		f 4 1971 1972 -1970 -1903
		f 4 1973 1974 -1972 -1905
		f 4 1975 1976 -1974 -1907
		f 4 1977 1978 -1976 -1909
		f 4 1979 1980 -1978 -1911
		f 4 1981 1982 -1980 -1913
		f 4 1983 1984 -1982 1985
		f 4 1986 -1986 -1912 -1841
		f 4 1987 1988 -1987 -1915
		f 4 1989 1990 -1988 -1917
		f 4 1991 1992 -1990 -1919
		f 4 1993 1994 -1992 -1921
		f 4 1995 1996 -1994 -1923
		f 4 1997 1998 -1996 -1925
		f 4 1999 2000 -1998 -1927
		f 4 2001 2002 -2000 -1929
		f 4 2003 2004 -2002 -1931
		f 4 2005 2006 -2004 -1933
		f 4 2007 2008 -2006 -1935
		f 4 2009 2010 -2008 -1937
		f 4 2011 2012 -2010 -1939
		f 4 2013 2014 -2012 -1941
		f 4 2015 2016 -2014 -1943
		f 4 2017 2018 -2016 -1945
		f 4 2019 2020 -2018 -1947
		f 4 2021 2022 -2020 -1949
		f 4 2023 2024 -2022 -1951
		f 4 2025 2026 -2024 -1953
		f 4 2027 2028 -2026 -1955
		f 4 2029 2030 -2028 -1957
		f 4 2031 2032 -2030 -1959
		f 4 2033 2034 -2032 -1961
		f 4 2035 2036 -2034 -1963
		f 4 2037 2038 -2036 -1965
		f 4 2039 2040 -2038 -1967
		f 4 2041 2042 -2040 -1969
		f 4 2043 2044 -2042 -1971
		f 4 2045 2046 -2044 -1973
		f 4 2047 2048 -2046 -1975
		f 4 2049 2050 -2048 -1977
		f 4 2051 2052 -2050 -1979
		f 4 2053 2054 -2052 -1981
		f 4 2055 2056 -2054 -1983
		f 4 2057 2058 -1984 -1989
		f 4 2059 2060 -2058 -1991
		f 4 2061 2062 -2060 -1993
		f 4 2063 2064 -2062 -1995
		f 4 2065 2066 -2064 -1997
		f 4 2067 2068 -2066 -1999
		f 4 2069 2070 -2068 -2001
		f 4 2071 2072 -2070 -2003
		f 4 2073 2074 -2072 -2005
		f 4 2075 2076 -2074 -2007
		f 4 2077 2078 -2076 -2009
		f 4 2079 2080 -2078 -2011
		f 4 2081 2082 -2080 -2013
		f 4 2083 2084 -2082 -2015
		f 4 2085 2086 -2084 -2017
		f 4 2087 2088 -2086 -2019
		f 4 2089 2090 -2088 -2021
		f 4 2091 2092 -2090 -2023
		f 4 2093 2094 -2092 -2025
		f 4 2095 2096 -2094 -2027
		f 4 2097 2098 -2096 -2029;
	setAttr ".fc[1000:1499]"
		f 4 2099 2100 -2098 -2031
		f 4 2101 2102 -2100 -2033
		f 4 2103 2104 -2102 -2035
		f 4 2105 2106 -2104 -2037
		f 4 2107 2108 -2106 -2039
		f 4 2109 2110 -2108 -2041
		f 4 2111 2112 -2110 -2043
		f 4 2113 2114 -2112 -2045
		f 4 2115 2116 -2114 -2047
		f 4 2117 2118 -2116 -2049
		f 4 2119 -738 2120 2121
		f 4 2122 2123 -2118 -2051
		f 4 2124 2125 2126 -2057
		f 4 2127 2128 -2125 2129
		f 4 2130 -2130 -2056 -1985
		f 4 2131 2132 -2131 -2059
		f 4 2133 2134 -2132 -2061
		f 4 2135 2136 -2134 -2063
		f 4 2137 2138 -2136 -2065
		f 4 2139 2140 -2138 -2067
		f 4 2141 2142 -2140 -2069
		f 4 2143 2144 -2142 -2071
		f 4 2145 2146 -2144 -2073
		f 4 2147 2148 -2146 -2075
		f 4 2149 2150 -2148 -2077
		f 4 2151 2152 -2150 -2079
		f 4 2153 2154 -2152 -2081
		f 4 2155 2156 -2154 -2083
		f 4 2157 2158 -2156 -2085
		f 4 2159 2160 -2158 -2087
		f 4 2161 2162 -2160 -2089
		f 4 2163 -75 -2162 -2091
		f 4 2164 2165 -2164 -2093
		f 4 2166 2167 -2165 -2095
		f 4 2168 2169 -2167 -2097
		f 4 2170 2171 -2169 -2099
		f 4 2172 2173 -2171 -2101
		f 4 2174 2175 -2173 -2103
		f 4 2176 2177 -2175 -2105
		f 4 2178 2179 -2177 -2107
		f 4 2180 2181 -2179 -2109
		f 4 2182 2183 -2181 -2111
		f 4 2184 2185 -2183 -2113
		f 4 2186 -2122 -2185 -2115
		f 4 2187 2188 -2187 -2117
		f 4 2189 2190 -2188 -2119
		f 4 2191 2192 -2190 -2124
		f 4 -322 2193 -2192 2194
		f 4 2195 2196 -320 -2126
		f 4 -2129 -69 2197 -2196
		f 4 2198 2199 2200 -321
		f 4 2201 2202 -2199 -2197
		f 4 2203 -70 -2128 -2133
		f 4 2204 -659 2205 2206
		f 4 2207 -691 -724 2208
		f 4 -764 -704 2209 2210
		f 4 -2206 -665 -727 2211
		f 4 2212 -671 -730 2213
		f 4 2214 -692 2215 -2203
		f 4 -754 -720 2216 2217
		f 4 -756 2218 -2205 2219
		f 4 -758 -679 2220 2221
		f 4 -760 -684 -2215 2222
		f 4 -2216 -689 -761 -2200
		f 4 -2210 -700 -736 2223
		f 4 -2217 -715 2224 2225
		f 4 -716 -518 -657 -2219
		f 4 -2225 -707 -721 -77
		f 4 -2221 -675 -2213 2226
		f 4 -722 -686 -2208 2227
		f 4 -73 -2223 -2202 -2198
		f 4 -2121 -743 2228 -2186
		f 4 -78 -723 2229 2230
		f 4 -2127 -323 2231 -2055
		f 4 2232 -2230 -2228 2233
		f 4 2234 -2234 -2209 2235
		f 4 2236 -2236 -726 2237
		f 4 2238 -2238 -741 2239
		f 4 2240 -2240 -735 2241
		f 4 2242 -2242 -740 2243
		f 4 2244 -2244 -749 2245
		f 4 2246 -2246 -757 2247
		f 4 2248 -2248 -2220 2249
		f 4 2250 -2250 -2207 2251
		f 4 2252 -2252 -2212 2253
		f 4 2254 -2254 -729 2255
		f 4 2256 -2256 -745 2257
		f 4 2258 -2258 -753 -71
		f 4 -2232 -2195 -2123 -2053
		f 4 -2201 -763 2259 -2194
		f 4 -2260 -765 2260 -2193
		f 4 -2261 -2211 2261 -2191
		f 4 -2262 -2224 -2120 -2189
		f 4 2262 -2184 -2229 -751
		f 4 2263 -2182 -2263 -759
		f 4 2264 -2180 -2264 -2222
		f 4 2265 -2178 -2265 -2227
		f 4 2266 -2176 -2266 -2214
		f 4 2267 -2174 -2267 -732
		f 4 2268 -2172 -2268 -747
		f 4 2269 -2170 -2269 -755
		f 4 2270 -2168 -2270 -2218
		f 4 -76 -2166 -2271 -2226
		f 4 -74 -2231 2271 -2163
		f 4 -2272 -2233 2272 -2161
		f 4 2273 -2259 -2204 -2135
		f 4 2274 -2257 -2274 -2137
		f 4 2275 -2255 -2275 -2139
		f 4 2276 -2253 -2276 -2141
		f 4 2277 -2251 -2277 -2143
		f 4 2278 -2249 -2278 -2145
		f 4 2279 -2247 -2279 -2147
		f 4 2280 -2245 -2280 -2149
		f 4 2281 -2243 -2281 -2151
		f 4 2282 -2241 -2282 -2153
		f 4 2283 -2239 -2283 -2155
		f 4 2284 -2237 -2284 -2157
		f 4 -2273 -2235 -2285 -2159
		f 4 2285 2286 2287 2288
		f 4 2289 2290 2291 2292
		f 4 2293 2294 2295 2296
		f 4 2297 2298 -2295 2299
		f 4 2300 2301 -2298 2302
		f 4 2303 2304 2305 2306
		f 4 2307 2308 2309 2310
		f 4 -2310 2311 -2301 2312
		f 4 2313 2314 2315 2316
		f 4 2317 2318 2319 2320
		f 4 2321 2322 -2319 2323
		f 4 2324 2325 2326 2327
		f 4 2328 2329 -2322 2330
		f 4 2331 2332 2333 2334
		f 4 2335 2336 2337 2338
		f 4 -2338 2339 -2329 2340
		f 4 2341 2342 -2332 2343
		f 4 2344 2345 2346 2347
		f 4 2348 -2317 -2346 2349
		f 4 2350 2351 -2349 2352
		f 4 2353 2354 2355 2356
		f 4 2357 -2357 2358 2359
		f 4 -2359 2360 -2351 2361
		f 4 2362 2363 2364 2365
		f 4 2366 2367 2368 2369
		f 4 2370 2371 -2304 2372
		f 4 2373 2374 -2372 2375
		f 4 2376 2377 -2374 2378
		f 4 2379 2380 2381 -2378
		f 4 2382 2383 2384 2385
		f 4 2386 2387 2388 2389
		f 4 -2385 2390 -2377 2391
		f 4 2392 2393 2394 2395
		f 4 2396 2397 2398 2399
		f 4 2400 2401 -2398 2402
		f 4 2403 2404 -2401 2405
		f 4 2406 2407 2408 -2405
		f 4 2409 2410 2411 2412
		f 4 -2412 2413 -2404 2414
		f 4 2415 2416 2417 2418
		f 4 2419 2420 -2417 2421
		f 4 2422 2423 -2420 2424
		f 4 2425 2426 2427 -2309
		f 4 2428 2429 2430 2431
		f 4 -2431 2432 -2423 2433
		f 4 2434 -2433 2435 2436
		f 4 -2418 2437 2438 2439
		f 4 2440 2441 2442 2443
		f 4 2444 2445 2446 2447
		f 4 2448 2449 2450 2451
		f 4 2452 -2452 2453 2454
		f 4 -2286 2455 2456 2457
		f 4 -2393 2458 2459 2460
		f 4 2461 2462 2463 2464
		f 4 2465 2466 2467 2468
		f 4 2469 2470 2471 2472
		f 4 -2472 2473 2474 2475
		f 4 2476 2477 -2466 2478
		f 4 2479 2480 2481 2482
		f 4 2483 2484 -2480 2485
		f 4 2486 2487 2488 2489
		f 4 2490 2491 2492 2493
		f 4 -2493 2494 -2484 2495
		f 4 2496 2497 -2487 2498
		f 4 2499 2500 2501 2502
		f 4 2503 2504 -2500 2505
		f 4 2506 2507 2508 2509
		f 4 2510 2511 2512 2513
		f 4 -2513 2514 -2504 2515
		f 4 2516 2517 -2507 2518
		f 4 2519 2520 2521 2522
		f 4 2523 2524 -2520 2525
		f 4 2526 2527 2528 2529
		f 4 2530 2531 2532 2533
		f 4 -2533 2534 -2524 2535
		f 4 2536 2537 -2527 2538
		f 4 2539 2540 2541 2542
		f 4 2543 2544 -2540 2545
		f 4 2546 2547 2548 2549
		f 4 2550 2551 2552 2553
		f 4 -2553 2554 -2544 2555
		f 4 2556 2557 -2547 2558
		f 4 2559 2560 2561 2562
		f 4 2563 2564 -2560 2565
		f 4 2566 2567 2568 2569
		f 4 2570 2571 2572 2573
		f 4 -2573 2574 -2564 2575
		f 4 2576 2577 -2567 2578
		f 4 2579 2580 2581 2582
		f 4 -2475 2583 -2580 2584
		f 4 -2290 2585 2586 2587
		f 4 -2342 2588 2589 2590
		f 4 -2325 2591 2592 2593
		f 4 2594 -2363 2595 2596
		f 4 2597 2598 -2294 -2457
		f 4 2599 2600 2601 2602
		f 4 2603 2604 2605 -2601
		f 4 2606 2607 2608 2609
		f 4 2610 -2610 2611 2612
		f 4 2613 -2613 2614 -2605
		f 4 2615 2616 2617 -2608
		f 4 2618 2619 2620 -2617
		f 4 2621 2622 2623 -2620
		f 4 2624 2625 2626 2627
		f 4 2628 -2628 2629 2630
		f 4 2631 -2631 2632 -2623
		f 4 2633 2634 2635 -2626
		f 4 2636 2637 2638 -2635
		f 4 2639 2640 2641 -2638
		f 4 2642 2643 2644 2645
		f 4 2646 -2646 2647 2648
		f 4 2649 -2649 2650 -2641
		f 4 2651 2652 2653 -2644
		f 4 2654 2655 2656 -2653
		f 4 2657 2658 2659 -2656
		f 4 2660 2661 2662 2663
		f 4 2664 -2664 2665 2666
		f 4 2667 -2667 2668 -2659
		f 4 2669 2670 2671 -2662
		f 4 2672 2673 2674 -2671
		f 4 2675 2676 2677 -2674
		f 4 2678 2679 2680 2681
		f 4 2682 -2682 2683 2684
		f 4 2685 -2685 2686 -2677
		f 4 2687 2688 2689 -2680
		f 4 2690 2691 2692 -2689
		f 4 2693 2694 2695 -2692
		f 4 2696 2697 2698 2699
		f 4 2700 -2700 2701 2702
		f 4 2703 -2703 2704 -2695
		f 4 2705 2706 2707 2708
		f 4 2709 2710 2711 -2302
		f 4 2712 2713 2714 -2340
		f 4 -2347 -2316 2715 2716
		f 4 -2602 2717 -2300 -2599
		f 4 -2606 2718 -2303 -2718
		f 4 -2609 -2586 2719 2720
		f 4 2721 2722 2723 2724
		f 4 2725 2726 2727 2728
		f 4 2729 2730 2731 2732
		f 4 2733 -2291 -2588 -2321
		f 4 2734 2735 2736 2737
		f 4 2738 -2308 -2720 -2293
		f 4 2739 2740 2741 -2323
		f 4 -2612 -2721 -2311 2742
		f 4 -2615 -2743 -2313 -2719
		f 4 -2618 2743 -2318 -2587
		f 4 2744 2745 -2730 2746
		f 4 -2728 2747 2748 2749
		f 4 -2732 2750 2751 2752
		f 4 -2715 2753 -2740 -2330
		f 4 2754 -2343 -2591 -2348
		f 4 -2712 2755 2756 -2299
		f 4 2757 2758 -2713 -2337
		f 4 -2621 2759 -2324 -2744
		f 4 -2624 2760 -2331 -2760
		f 4 -2627 -2589 2761 2762
		f 4 -2752 2763 2764 2765
		f 4 2766 2767 2768 2769
		f 4 2770 2771 2772 2773
		f 4 2774 2775 2776 2777
		f 4 -2327 2778 2779 2780
		f 4 2781 -2336 -2762 -2344
		f 4 2782 2783 2784 2785
		f 4 -2630 -2763 -2339 2786
		f 4 -2633 -2787 -2341 -2761
		f 4 -2636 2787 -2345 -2590
		f 4 2788 2789 -2771 2790
		f 4 -2769 2791 2792 2793
		f 4 2794 2795 -2441 2796
		f 4 -2356 2797 2798 -2361
		f 4 -2296 -2757 2799 2800
		f 4 -2428 2801 -2710 -2312
		f 4 -2799 2802 -2314 -2352
		f 4 -2639 2803 -2350 -2788
		f 4 -2642 2804 -2353 -2804
		f 4 -2645 -2592 2805 2806
		f 4 2807 -2738 2808 2809
		f 4 2810 2811 2812 2813
		f 4 2814 -2709 -2800 2815
		f 4 2816 -2326 -2594 -2373
		f 4 2817 2818 2819 2820
		f 4 2821 -2358 -2806 -2328
		f 4 -2399 2822 2823 2824
		f 4 -2648 -2807 -2360 2825
		f 4 -2651 -2826 -2362 -2805
		f 4 -2654 2826 -2371 -2593
		f 4 2827 2828 2829 2830
		f 4 2831 2832 2833 2834
		f 4 2835 2836 2837 2838
		f 4 -2365 2839 2840 2841
		f 4 -2435 2842 2843 -2424
		f 4 -2320 -2742 -2809 2844
		f 4 2845 2846 -2380 -2391
		f 4 -2657 2847 -2376 -2827
		f 4 -2660 2848 -2379 -2848
		f 4 -2663 -2596 2849 2850
		f 4 2851 2852 2853 -2584
		f 4 -2854 2854 2855 -2581
		f 4 2856 2857 2858 -2578
		f 4 2859 -2364 -2595 -2400
		f 4 -2382 2860 -2305 -2375
		f 4 2861 -2383 -2850 -2366
		f 4 2862 2863 2864 2865
		f 4 -2666 -2851 -2386 2866
		f 4 -2669 -2867 -2392 -2849
		f 4 -2672 2867 -2397 -2597
		f 4 2868 2869 -2795 2870
		f 4 2871 2872 -2829 2873
		f 4 2874 2875 -2869 2876
		f 4 2877 2878 -2846 -2384
		f 4 2879 2880 -2439 2881
		f 4 -2811 2882 -2436 -2430
		f 4 2883 2884 2885 2886
		f 4 -2675 2887 -2403 -2868
		f 4 -2678 2888 -2406 -2888
		f 4 -2681 -2459 2889 2890
		f 4 -2426 -2739 2891 -2464
		f 4 2892 2893 -2836 2894
		f 4 -2834 2895 2896 2897
		f 4 2898 -2394 -2461 -2419
		f 4 -2409 2899 -2823 -2402
		f 4 2900 -2410 -2890 -2396
		f 4 2901 2902 2903 2904
		f 4 -2684 -2891 -2413 2905
		f 4 -2687 -2906 -2415 -2889
		f 4 -2690 2906 -2416 -2460
		f 4 2907 2908 2909 2910
		f 4 2911 2912 2913 -2575
		f 4 2914 2915 -2912 -2572
		f 4 2916 2917 2918 -2411
		f 4 -2919 2919 -2407 -2414
		f 4 -2292 2920 2921 -2892
		f 4 -2693 2922 -2422 -2907
		f 4 -2696 2923 -2425 -2923
		f 4 -2699 -2456 2924 2925
		f 4 -2859 2926 2927 -2568
		f 4 2928 2929 -2894 2930
		f 4 2931 2932 2933 -2714
		f 4 2934 -2287 -2458 -2297
		f 4 -2844 2935 -2438 -2421
		f 4 -2812 -2429 -2925 -2289
		f 4 -2288 2936 2937 -2813
		f 4 -2702 -2926 -2432 2938
		f 4 -2705 -2939 -2434 -2924
		f 4 2939 -2603 -2598 -2698
		f 4 2940 -2786 -2716 2941
		f 4 -2921 -2734 -2845 -2737
		f 4 -2910 2942 2943 2944
		f 4 2945 2946 2947 2948
		f 4 2949 -2390 2950 2951
		f 4 -2914 2952 2953 -2565
		f 4 -2454 -2451 2954 2955
		f 4 -2838 2956 2957 -2908
		f 4 -2951 2958 2959 2960
		f 4 2961 2962 -2370 2963
		f 4 2964 2965 2966 2967
		f 4 2968 -2778 2969 2970
		f 4 -2448 2971 -2828 2972
		f 4 2973 -2831 2974 -2855
		f 4 2975 -2835 2976 -2858
		f 4 2977 -2839 2978 -2913
		f 4 2979 -2895 -2978 -2916
		f 4 -2977 -2898 2980 -2927
		f 4 -2979 -2911 2981 -2953
		f 4 -2982 -2945 2982 2983
		f 4 2984 -2949 2985 2986
		f 4 2987 -2952 2988 2989
		f 4 2990 2991 -2988 2992
		f 4 -2986 2993 2994 2995
		f 4 -2989 2996 2997 2998
		f 4 -2998 2999 3000 3001
		f 4 3002 3003 3004 3005
		f 4 3006 3007 3008 3009
		f 4 3010 3011 -3007 3012
		f 4 -3005 3013 3014 3015
		f 4 -3009 3016 3017 3018
		f 4 -3018 3019 3020 3021
		f 4 3022 3023 3024 3025
		f 4 3026 3027 3028 3029
		f 4 3030 3031 -3027 3032
		f 4 -3025 3033 3034 3035
		f 4 -3029 3036 -2722 3037
		f 4 3038 -2794 3039 -2467
		f 4 3040 -2791 3041 -2471
		f 4 -3042 -2774 -2852 -2474
		f 4 -2773 -2973 -2974 -2853
		f 4 3042 3043 3044 -2792
		f 4 3045 -2970 3046 -2790
		f 4 3047 3048 -2938 -2707
		f 4 -2937 -2935 -2801 -2708
		f 4 3049 3050 3051 3052
		f 4 3053 -2465 -2922 -2736
		f 4 3054 -2770 -3039 -2478
		f 4 3055 -2766 3056 -2481
		f 4 3057 -2753 -3056 -2485
		f 4 -3047 -2777 -2445 -2772
		f 4 3058 3059 -3043 -2768
		f 4 3060 -3052 3061 -2764
		f 4 3062 -2899 -2440 3063
		f 4 3064 3065 -2437 3066
		f 4 -2903 3067 3068 -2918
		f 4 3069 -2750 3070 -2488
		f 4 3071 -2747 3072 -2492
		f 4 -3073 -2733 -3058 -2495
		f 4 -2955 3073 -3061 -2751
		f 4 3074 3075 3076 -2748
		f 4 3077 3078 3079 -2746
		f 4 -2917 -2901 3080 -2904
		f 4 3081 3082 3083 3084
		f 4 3085 3086 3087 3088
		f 4 3089 -2729 -3070 -2498
		f 4 3090 -2725 3091 -2501
		f 4 3092 -3038 -3091 -2505
		f 4 -3080 3093 -2956 -2731
		f 4 3094 3095 -3075 -2727
		f 4 3096 -3088 3097 -2723
		f 4 -2840 -2860 -2825 -2886
		f 4 3098 -3081 -2395 -3063
		f 4 3099 3100 3101 3102
		f 4 3103 -3036 3104 -2508
		f 4 3105 -3033 3106 -2512
		f 4 -3107 -3030 -3093 -2515
		f 4 -2965 3107 -3097 -3037
		f 4 3108 3109 3110 -3034
		f 4 3111 -3102 3112 -3032
		f 4 -2878 -2862 -2842 -2865
		f 4 -3084 3113 3114 -3096
		f 4 3115 3116 3117 3118
		f 4 -3115 3119 3120 -3076
		f 4 3121 -3026 -3104 -2518
		f 4 3122 -3022 3123 -2521
		f 4 3124 -3019 -3123 -2525
		f 4 -3113 3125 -2966 -3028
		f 4 3126 3127 -3109 -3024
		f 4 3128 -3118 3129 -3020
		f 4 -2779 -2817 -2307 3130
		f 4 3131 -2866 -2841 -2885
		f 4 3132 -2887 -2824 3133
		f 4 3134 3135 3136 3137
		f 4 3138 -3016 3139 -2528
		f 4 3140 -3013 3141 -2532
		f 4 -3142 -3010 -3125 -2535
		f 4 -2964 3142 -3129 -3017
		f 4 3143 3144 3145 -3014
		f 4 3146 -3137 3147 -3012
		f 4 -2354 -2822 -2781 -2820
		f 4 3148 3149 3150 3151
		f 4 3152 3153 3154 3155
		f 4 3156 3157 -3149 3158
		f 4 3159 -3006 -3139 -2538
		f 4 3160 -3002 3161 -2541
		f 4 3162 -2999 -3161 -2545
		f 4 -3148 3163 -2962 -3008
		f 4 3164 3165 -3144 -3004
		f 4 3166 -3155 3167 -3000
		f 4 -2333 -2755 -2717 -2785
		f 4 3168 3169 -2334 -2784
		f 4 3170 -2821 -2780 3171
		f 4 3172 -2387 3173 3174
		f 4 3175 -2996 3176 -2548
		f 4 3177 -2993 3178 -2552
		f 4 -3179 -2990 -3163 -2555
		f 4 -2961 3179 -3167 -2997
		f 4 -2948 3180 3181 -2994
		f 4 3182 -3174 -2950 -2992
		f 4 -2758 -2782 -2335 3183
		f 4 -2934 3184 3185 -2754
		f 4 3186 3187 -2943 3188
		f 4 3189 -3119 -3143 -2369
		f 4 3190 -2987 -3176 -2558
		f 4 -2954 -2984 3191 -2561
		f 4 3192 3193 3194 -2688
		f 4 -3195 3195 3196 -2691
		f 4 -3197 3197 3198 -2694
		f 4 -3199 3199 3200 -2704
		f 4 -3201 3201 3202 -2701
		f 4 -3203 3203 3204 -2697
		f 4 -3205 3205 3206 -2940
		f 4 -3207 3207 3208 -2600
		f 4 -3209 3209 3210 -2604
		f 4 -3211 3211 3212 -2614;
	setAttr ".fc[1500:1999]"
		f 4 -3213 3213 3214 -2611
		f 4 -3215 3215 3216 -2607
		f 4 -3217 3217 3218 -2616
		f 4 -3219 3219 3220 -2619
		f 4 -3221 3221 3222 -2622
		f 4 -3223 3223 3224 -2632
		f 4 -3225 3225 3226 -2629
		f 4 -3227 3227 3228 -2625
		f 4 -3229 3229 3230 -2634
		f 4 -3231 3231 3232 -2637
		f 4 -3233 3233 3234 -2640
		f 4 -3235 3235 3236 -2650
		f 4 -3237 3237 3238 -2647
		f 4 -3239 3239 3240 -2643
		f 4 -3241 3241 3242 -2652
		f 4 -3243 3243 3244 -2655
		f 4 -3245 3245 3246 -2658
		f 4 -3247 3247 3248 -2668
		f 4 -3249 3249 3250 -2665
		f 4 -3251 3251 3252 -2661
		f 4 -3253 3253 3254 -2670
		f 4 -3255 3255 3256 -2673
		f 4 -3257 3257 3258 -2676
		f 4 -3259 3259 3260 -2686
		f 4 -3261 3261 3262 -2683
		f 4 -3263 3263 -3193 -2679
		f 3 3264 3265 -3194
		f 3 3266 -3265 -3264
		f 3 3267 -3267 -3262
		f 3 3268 -3268 -3260
		f 3 3269 -3269 -3258
		f 3 3270 -3270 -3256
		f 3 3271 -3271 -3254
		f 3 3272 -3272 -3252
		f 3 3273 -3273 -3250
		f 3 3274 -3274 -3248
		f 3 3275 -3275 -3246
		f 3 3276 -3276 -3244
		f 3 3277 -3277 -3242
		f 3 3278 -3278 -3240
		f 3 3279 -3279 -3238
		f 3 3280 -3280 -3236
		f 3 3281 -3281 -3234
		f 3 3282 -3282 -3232
		f 3 3283 -3283 -3230
		f 3 3284 -3284 -3228
		f 3 3285 -3285 -3226
		f 3 3286 -3286 -3224
		f 3 3287 -3287 -3222
		f 3 3288 -3288 -3220
		f 3 3289 -3289 -3218
		f 3 3290 -3290 -3216
		f 3 3291 -3291 -3214
		f 3 3292 -3292 -3212
		f 3 3293 -3293 -3210
		f 3 3294 -3294 -3208
		f 3 3295 -3295 -3206
		f 3 3296 -3296 -3204
		f 3 3297 -3297 -3202
		f 3 3298 -3298 -3200
		f 3 3299 -3299 -3198
		f 3 -3266 -3300 -3196
		f 4 3300 3301 3302 3303
		f 4 3304 3305 -3301 -3110
		f 4 3306 3307 -3305 -3128
		f 4 3308 3309 -3307 3310
		f 4 3311 3312 -3309 3313
		f 4 3314 3315 -3312 3316
		f 4 3317 3318 3319 3320
		f 4 -3320 3321 3322 3323
		f 4 3324 3325 3326 3327
		f 4 3328 3329 -3325 -3145
		f 4 3330 3331 -3329 -3166
		f 4 3332 3333 -3331 3334
		f 4 3335 3336 3337 3338
		f 4 -3338 3339 3340 3341
		f 4 -3341 3342 3343 3344
		f 4 3345 3346 3347 3348
		f 4 3349 3350 -3346 3351
		f 4 3352 3353 3354 3355
		f 4 -3355 3356 3357 3358
		f 4 3359 3360 3361 3362
		f 4 3363 3364 3365 3366
		f 4 -3366 3367 3368 3369
		f 4 -3369 3370 3371 3372
		f 4 -3372 3373 3374 3375
		f 4 3376 3377 3378 3379
		f 4 3380 3381 -3377 -2896
		f 4 3382 3383 -3381 -2833
		f 4 3384 3385 -3383 3386
		f 4 3387 3388 3389 3390
		f 4 -3390 3391 3392 3393
		f 4 -3393 3394 3395 3396
		f 4 3397 3398 3399 3400
		f 4 3401 3402 -3398 3403
		f 4 3404 3405 3406 3407
		f 4 3408 3409 3410 -3060
		f 4 3411 3412 -3409 3413
		f 4 3414 3415 3416 -2468
		f 4 3417 3418 3419 -3191
		f 4 3420 3421 3422 -2477
		f 4 3423 3424 3425 -2569
		f 4 3426 3427 3428 -2767
		f 4 3429 3430 3431 -2793
		f 4 -3432 3432 -3415 -3040
		f 4 3433 3434 -3430 -3045
		f 4 3435 3436 3437 -2981
		f 4 -3423 3438 -3427 -3055
		f 4 3439 3440 3441 -2976
		f 4 -3429 3442 3443 -3059
		f 4 3444 3445 3446 -2489
		f 4 3447 3448 3449 -3182
		f 4 3450 3451 3452 -2497
		f 4 3453 3454 3455 -3177
		f 4 3456 3457 3458 -2726
		f 4 3459 3460 3461 -2749
		f 4 -3462 3462 -3445 -3071
		f 4 -3151 3463 -3460 -3077
		f 4 -3438 3464 -3424 -2928
		f 4 -3453 3465 -3457 -3090
		f 4 3466 3467 -3436 -2897
		f 4 -3459 3468 3469 -3095
		f 4 3470 3471 3472 -2509
		f 4 -3450 3473 -3454 -2995
		f 4 3474 3475 3476 -2517
		f 4 -3420 3477 3478 -2985
		f 4 3479 3480 3481 -3023
		f 4 3482 3483 3484 -3035
		f 4 -3485 3485 -3471 -3105
		f 4 3486 3487 -3483 -3111
		f 4 3488 3489 -3440 -2857
		f 4 -3477 3490 -3480 -3122
		f 4 -3442 3491 3492 -2832
		f 4 -3482 3493 3494 -3127
		f 4 3495 3496 3497 -2529
		f 4 -3479 3498 3499 -2946
		f 4 3500 3501 3502 -2537
		f 4 3503 3504 -3418 -2557
		f 4 3505 3506 3507 -3003
		f 4 3508 3509 3510 -3015
		f 4 -3511 3511 -3496 -3140
		f 4 3512 3513 -3509 -3146
		f 4 -3456 3514 3515 -2549
		f 4 -3503 3516 -3506 -3160
		f 4 3517 3518 -3489 -2577
		f 4 -3508 3519 3520 -3165
		f 4 3521 3522 3523 -2503
		f 4 -3524 3524 3525 -2506
		f 4 -3526 3526 3527 -2516
		f 4 -3528 3528 3529 -2514
		f 4 3530 3531 3532 -2574
		f 4 3533 3534 -3531 -2576
		f 4 3535 3536 -3534 -2566
		f 4 3537 3538 -3536 -2563
		f 4 3539 3540 3541 -2523
		f 4 -3542 3542 3543 -2526
		f 4 -3544 3544 3545 -2536
		f 4 -3546 3546 3547 -2534
		f 4 3548 3549 3550 -2543
		f 4 -3551 3551 3552 -2546
		f 4 -3553 3553 3554 -2556
		f 4 -3555 3555 3556 -2554
		f 4 3557 3558 3559 -2583
		f 4 -3560 3560 3561 -2585
		f 4 -3562 3562 3563 -2476
		f 4 -3564 3564 3565 -2473
		f 4 3566 3567 3568 -2483
		f 4 -3569 3569 3570 -2486
		f 4 -3571 3571 3572 -2496
		f 4 -3573 3573 3574 -2494
		f 4 3575 3576 3577 3578
		f 4 3579 3580 -3576 3581
		f 4 3582 3583 -3580 3584
		f 4 3585 3586 -3583 -2479
		f 4 3587 3588 -3586 -2469
		f 4 3589 3590 -3588 3591
		f 4 3592 3593 -3590 3594
		f 4 3595 3596 -3593 3597
		f 4 3598 3599 -3596 3600
		f 4 3601 3602 -3599 -2579
		f 4 3603 3604 -3602 -2570
		f 4 3605 3606 -3604 3607
		f 4 3608 3609 -3606 3610
		f 4 3611 3612 -3609 3613
		f 4 3614 3615 -3612 3616
		f 4 3617 3618 -3615 -2559
		f 4 3619 3620 -3618 -2550
		f 4 3621 3622 -3620 3623
		f 4 3624 3625 -3622 3626
		f 4 3627 3628 -3625 3629
		f 4 3630 3631 -3628 3632
		f 4 3633 3634 -3631 -2539
		f 4 3635 3636 -3634 -2530
		f 4 3637 3638 -3636 3639
		f 4 3640 3641 -3638 3642
		f 4 3643 3644 -3641 3645
		f 4 3646 3647 -3644 3648
		f 4 3649 3650 -3647 -2519
		f 4 3651 3652 -3650 -2510
		f 4 3653 3654 -3652 3655
		f 4 3656 3657 -3654 3658
		f 4 3659 3660 -3657 3661
		f 4 3662 3663 -3660 3664
		f 4 3665 3666 -3663 -2499
		f 4 3667 3668 -3666 -2490
		f 4 -3578 3669 -3668 3670
		f 4 3671 3672 3673 -3541
		f 4 -3540 -2522 3674 3675
		f 4 -3675 -3124 3676 3677
		f 4 -3677 -3021 3678 3679
		f 4 -3679 -3130 -3117 3680
		f 4 3681 3682 3683 -3116
		f 4 3684 3685 -3682 -3190
		f 4 3686 3687 -3685 -2368
		f 4 -2367 -2963 3688 3689
		f 4 -3689 -3164 -3136 3690
		f 4 3691 3692 3693 -3135
		f 4 -3138 -3147 3694 3695
		f 4 -3695 -3011 3696 3697
		f 4 -3697 -3141 3698 3699
		f 4 -3699 -2531 -3548 3700
		f 4 3701 3702 3703 -3547
		f 4 3704 3705 -3702 -3545
		f 4 -3674 3706 -3705 -3543
		f 4 3707 -3178 3708 3709
		f 4 3710 -2991 -3708 3711
		f 4 -3175 -3183 -3711 3712
		f 4 3713 3714 3715 -3173
		f 4 -3716 3716 3717 -2388
		f 4 3718 -2959 -2389 3719
		f 4 3720 -2960 -3719 3721
		f 4 -3156 -3180 -3721 3722
		f 4 3723 3724 3725 -3153
		f 4 3726 -3168 -3154 3727
		f 4 3728 -3001 -3727 3729
		f 4 3730 -3162 -3729 3731
		f 4 -3549 -2542 -3731 3732
		f 4 3733 3734 3735 -3550
		f 4 -3736 3736 3737 -3552
		f 4 -3738 3738 3739 -3554
		f 4 -3740 3740 3741 -3556
		f 4 -3709 -2551 -3557 3742
		f 4 3743 -3092 3744 3745
		f 4 -3745 -2724 3746 3747
		f 4 -3747 -3098 -3087 3748
		f 4 3749 3750 3751 -3086
		f 4 -3089 -3108 3752 3753
		f 4 -3753 -2968 3754 3755
		f 4 -3755 -2967 3756 3757
		f 4 -3757 -3126 -3101 3758
		f 4 3759 3760 3761 -3100
		f 4 -3103 -3112 3762 3763
		f 4 -3763 -3031 3764 3765
		f 4 -3765 -3106 3766 3767
		f 4 -3767 -2511 -3530 3768
		f 4 3769 3770 3771 -3529
		f 4 3772 3773 -3770 -3527
		f 4 3774 3775 -3773 -3525
		f 4 3776 3777 -3775 -3523
		f 4 -3522 -2502 -3744 3778
		f 4 3779 -2765 3780 3781
		f 4 -3781 -3062 -3051 3782
		f 4 3783 3784 3785 -3050
		f 4 -3053 -3074 -2450 3786
		f 4 3787 3788 3789 -2449
		f 4 3790 3791 -3788 -2453
		f 4 -2455 -3094 3792 3793
		f 4 -3793 -3079 3794 3795
		f 4 -3795 -3078 3796 3797
		f 4 -3797 -2745 3798 3799
		f 4 -3799 -3072 3800 3801
		f 4 -3801 -2491 -3575 3802
		f 4 3803 3804 3805 -3574
		f 4 3806 3807 -3804 -3572
		f 4 3808 3809 -3807 -3570
		f 4 3810 3811 -3809 -3568
		f 4 -3567 -2482 3812 3813
		f 4 -3813 -3057 -3780 3814
		f 4 3815 -2856 3816 3817
		f 4 -3558 -2582 -3816 3818
		f 4 3819 3820 3821 -3559
		f 4 -3822 3822 3823 -3561
		f 4 -3824 3824 3825 -3563
		f 4 -3826 3826 3827 -3565
		f 4 3828 -2470 -3566 3829
		f 4 3830 -3041 -3829 3831
		f 4 3832 -2789 -3831 3833
		f 4 -2971 -3046 -3833 3834
		f 4 3835 3836 3837 -2969
		f 4 -3838 3838 3839 -2775
		f 4 3840 -2446 -2776 3841
		f 4 3842 -2447 -3841 3843
		f 4 -2874 -2972 -3843 3844
		f 4 3845 3846 3847 -2872
		f 4 3848 -2830 -2873 3849
		f 4 -3817 -2975 -3849 3850
		f 4 3851 -2837 -2930 3852
		f 4 3853 -2957 -3852 3854
		f 4 3855 -2958 -3854 3856
		f 4 -3189 -2909 -3856 3857
		f 4 3858 3859 3860 -3187
		f 4 3861 -2944 -3188 3862
		f 4 3863 -2983 -3862 3864
		f 4 3865 -3192 -3864 3866
		f 4 -3538 -2562 -3866 3867
		f 4 3868 3869 3870 -3539
		f 4 -3871 3871 3872 -3537
		f 4 -3873 3873 3874 -3535
		f 4 -3875 3875 3876 -3532
		f 4 3877 -2571 -3533 3878
		f 4 3879 -2915 -3878 3880
		f 4 3881 -2980 -3880 3882
		f 4 -2931 -2893 -3882 3883
		f 4 3884 3885 3886 -2929
		f 4 3887 -3769 -3772 -3472
		f 4 3888 -3656 -3473 -3771
		f 4 3889 -3659 -3889 -3774
		f 4 3890 -3662 -3890 -3776
		f 4 -3451 -3665 -3891 -3778
		f 4 -3777 -3779 3891 -3452
		f 4 -3892 -3746 3892 -3466
		f 4 -3893 -3748 3893 -3458
		f 4 -3894 -3749 -3752 -3469
		f 4 -2875 -3085 -3470 -3751
		f 4 -3750 -3754 3894 -2876
		f 4 -3895 -3756 3895 -2870
		f 4 -3896 -3758 3896 -2796
		f 4 -3897 -3759 -3762 -2442
		f 4 -3487 -3304 -2443 -3761
		f 4 -3760 -3764 3897 -3488
		f 4 -3898 -3766 3898 -3484
		f 4 -3899 -3768 -3888 -3486
		f 4 3899 -3782 3900 -3428
		f 4 3901 -3815 -3900 -3439
		f 4 -3811 -3814 -3902 -3422
		f 4 -3421 -3585 3902 -3812
		f 4 -3903 -3582 3903 -3810
		f 4 -3904 -3579 3904 -3808
		f 4 -3905 -3671 -3447 -3805
		f 4 3905 -3803 -3806 -3446
		f 4 3906 -3802 -3906 -3463
		f 4 3907 -3800 -3907 -3461
		f 4 3908 -3798 -3908 -3464
		f 4 3909 -3796 -3909 -3150
		f 4 -3791 -3794 -3910 -3158
		f 4 -3157 -3356 3910 -3792
		f 4 -3911 -3359 -3407 -3789
		f 4 -3784 -3787 -3790 -3406
		f 4 -3405 -3414 -3444 -3785
		f 4 -3901 -3783 -3786 -3443
		f 4 3911 -3700 3912 -3512
		f 4 3913 -3698 -3912 -3510
		f 4 -3692 -3696 -3914 -3514
		f 4 -3513 -3328 -3323 -3693
		f 4 3914 -3691 -3694 -3322
		f 4 -3687 -3690 -3915 -3319
		f 4 -3318 -3317 3915 -3688
		f 4 -3916 -3314 3916 -3686
		f 4 -3917 -3311 -3495 -3683
		f 4 3917 -3681 -3684 -3494
		f 4 3918 -3680 -3918 -3481
		f 4 3919 -3678 -3919 -3491
		f 4 -3672 -3676 -3920 -3476
		f 4 -3475 -3649 3920 -3673
		f 4 -3921 -3646 3921 -3707
		f 4 -3922 -3643 3922 -3706
		f 4 -3923 -3640 -3498 -3703
		f 4 -3913 -3701 -3704 -3497
		f 4 3923 -3743 -3742 -3515
		f 4 3924 -3624 -3516 -3741
		f 4 3925 -3627 -3925 -3739
		f 4 3926 -3630 -3926 -3737
		f 4 -3501 -3633 -3927 -3735
		f 4 -3734 -3733 3927 -3502
		f 4 -3928 -3732 3928 -3517
		f 4 -3929 -3730 3929 -3507
		f 4 -3930 -3728 -3726 -3520
		f 4 -3336 -3335 -3521 -3725
		f 4 -3724 -3723 3930 -3337
		f 4 -3931 -3722 3931 -3340
		f 4 -3932 -3720 -3718 -3343
		f 4 3932 -3349 -3344 -3717
		f 4 -3448 -3352 -3933 -3715
		f 4 -3714 -3713 3933 -3449
		f 4 -3934 -3712 3934 -3474
		f 4 -3935 -3710 -3924 -3455
		f 4 3935 -3879 -3877 -3425
		f 4 3936 -3608 -3426 -3876
		f 4 3937 -3611 -3937 -3874
		f 4 3938 -3614 -3938 -3872
		f 4 -3504 -3617 -3939 -3870
		f 4 -3869 -3868 3939 -3505
		f 4 -3940 -3867 3940 -3419
		f 4 -3941 -3865 3941 -3478
		f 4 -3942 -3863 -3861 -3499
		f 4 -3364 -3363 -3500 -3860
		f 4 -3859 -3858 3942 -3365
		f 4 -3943 -3857 3943 -3368
		f 4 -3944 -3855 3944 -3371
		f 4 -3945 -3853 -3887 -3374
		f 4 -3467 -3380 -3375 -3886
		f 4 -3885 -3884 3945 -3468
		f 4 -3946 -3883 3946 -3437
		f 4 -3947 -3881 -3936 -3465
		f 4 3947 -3830 -3828 -3416
		f 4 3948 -3592 -3417 -3827
		f 4 3949 -3595 -3949 -3825
		f 4 3950 -3598 -3950 -3823
		f 4 -3518 -3601 -3951 -3821
		f 4 -3820 -3819 3951 -3519
		f 4 -3952 -3818 3952 -3490
		f 4 -3953 -3851 3953 -3441
		f 4 -3954 -3850 -3848 -3492
		f 4 -3388 -3387 -3493 -3847
		f 4 -3846 -3845 3954 -3389
		f 4 -3955 -3844 3955 -3392
		f 4 -3956 -3842 -3840 -3395
		f 4 3956 -3401 -3396 -3839
		f 4 -3434 -3404 -3957 -3837
		f 4 -3836 -3835 3957 -3435
		f 4 -3958 -3834 3958 -3431
		f 4 -3959 -3832 -3948 -3433
		f 4 -2942 -2315 3959 -3334
		f 4 -3333 -3339 3960 -2941
		f 4 -3961 -3342 3961 -2783
		f 4 -3962 -3345 -3348 -3169
		f 4 3962 -3184 -3170 -3347
		f 4 -2932 -2759 -3963 -3351
		f 4 -3350 -3181 3963 -2933
		f 4 -3964 -2947 -3362 -3185
		f 4 -2810 -2741 -3186 -3361
		f 4 -3360 -3367 3964 -2808
		f 4 -3965 -3370 3965 -2735
		f 4 -3966 -3373 3966 -3054
		f 4 -3967 -3376 -3379 -2462
		f 4 3967 -2427 -2463 -3378
		f 4 3968 -2802 -3968 -3382
		f 4 3969 -2711 -3969 -3384
		f 4 -2816 -2756 -3970 -3386
		f 4 -3385 -3391 3970 -2815
		f 4 -3971 -3394 3971 -2706
		f 4 -3972 -3397 -3400 -3048
		f 4 3972 -2814 -3049 -3399
		f 4 -3067 -2883 -3973 -3403
		f 4 -3402 -3044 -3411 -3065
		f 4 3973 -2843 -3066 -3410
		f 4 -2882 -2936 -3974 -3413
		f 4 -3412 -3408 -3358 -2880
		f 4 3974 -3064 -2881 -3357
		f 4 -2905 -3099 -3975 -3354
		f 4 -3353 -3159 3975 -2902
		f 4 -3976 -3152 -3121 -3068
		f 4 3976 -2920 -3069 -3120
		f 4 3977 -2408 -3977 -3114
		f 4 -3134 -2900 -3978 -3083
		f 4 -3082 -2877 3978 -3133
		f 4 -3979 -2871 3979 -2884
		f 4 -3980 -2797 3980 -3132
		f 4 -3981 -2444 -3303 -2863
		f 4 3981 -2879 -2864 -3302
		f 4 3982 -2847 -3982 -3306
		f 4 3983 -2381 -3983 -3308
		f 4 3984 -2861 -3984 -3310
		f 4 3985 -2306 -3985 -3313
		f 4 -3172 -3131 -3986 -3316
		f 4 -3315 -3321 3986 -3171
		f 4 -3987 -3324 -3327 -2818
		f 4 3987 -2355 -2819 -3326
		f 4 3988 -2798 -3988 -3330
		f 4 -3960 -2803 -3989 -3332
		f 4 11 3990 -3992 -3990
		f 4 12 3992 -3994 -3991
		f 4 13 3994 -3996 -3993
		f 4 14 3996 -3998 -3995
		f 4 15 3998 -4000 -3997
		f 4 16 4000 -4002 -3999
		f 4 17 4002 -4004 -4001
		f 4 18 4004 -4006 -4003
		f 4 19 4006 -4008 -4005
		f 4 20 4008 -4010 -4007
		f 4 21 3989 -4011 -4009
		f 3 3991 4012 -4012
		f 3 3993 4013 -4013
		f 3 3995 4014 -4014
		f 3 3997 4015 -4015
		f 3 3999 4016 -4016
		f 3 4001 4017 -4017
		f 3 4003 4018 -4018
		f 3 4005 4019 -4019
		f 3 4007 4020 -4020
		f 3 4009 4021 -4021
		f 3 4010 4011 -4022
		f 4 0 4023 -4025 -4023
		f 4 1 4025 -4027 -4024
		f 4 2 4027 -4029 -4026
		f 4 3 4029 -4031 -4028
		f 4 4 4031 -4033 -4030
		f 4 5 4033 -4035 -4032
		f 4 6 4035 -4037 -4034
		f 4 7 4037 -4039 -4036;
	setAttr ".fc[2000:2049]"
		f 4 8 4039 -4041 -4038
		f 4 9 4041 -4043 -4040
		f 4 10 4022 -4044 -4042
		f 3 4024 4045 -4045
		f 3 4026 4046 -4046
		f 3 4028 4047 -4047
		f 3 4030 4048 -4048
		f 3 4032 4049 -4049
		f 3 4034 4050 -4050
		f 3 4036 4051 -4051
		f 3 4038 4052 -4052
		f 3 4040 4053 -4053
		f 3 4042 4054 -4054
		f 3 4043 4044 -4055
		f 3 27 4056 -4056
		f 3 28 4057 -4057
		f 3 29 4058 -4058
		f 3 30 4059 -4059
		f 3 31 4060 -4060
		f 3 32 4061 -4061
		f 3 33 4062 -4062
		f 3 34 4063 -4063
		f 3 35 4064 -4064
		f 3 36 4065 -4065
		f 3 37 4066 -4066
		f 3 38 4067 -4067
		f 3 39 4068 -4068
		f 3 40 4069 -4069
		f 3 41 4070 -4070
		f 3 42 4071 -4071
		f 3 43 4072 -4072
		f 3 44 4073 -4073
		f 3 45 4074 -4074
		f 3 46 4075 -4075
		f 3 47 4076 -4076
		f 3 48 4077 -4077
		f 3 49 4078 -4078
		f 3 50 4079 -4079
		f 3 51 4080 -4080
		f 3 52 4081 -4081
		f 3 53 4082 -4082
		f 3 54 4083 -4083
		f 3 55 4084 -4084
		f 3 56 4085 -4085
		f 3 57 4086 -4086
		f 3 58 4087 -4087
		f 3 59 4088 -4088
		f 3 60 4089 -4089
		f 3 61 4090 -4090
		f 3 62 4055 -4091;
	setAttr ".cd" -type "dataPolyComponent" Index_Data Edge 0 ;
	setAttr ".cvd" -type "dataPolyComponent" Index_Data Vertex 0 ;
	setAttr ".pd[0]" -type "dataPolyComponent" Index_Data UV 0 ;
	setAttr ".hfd" -type "dataPolyComponent" Index_Data Face 0 ;
	setAttr ".de" 1;
	setAttr ".dr" 3;
	setAttr ".dsm" 2;
select -ne :time1;
	setAttr -av -k on ".cch";
	setAttr -k on ".fzn";
	setAttr -av -cb on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr ".o" 0;
	setAttr -av ".unw";
	setAttr -av -k on ".etw";
	setAttr -av -k on ".tps";
	setAttr -av -k on ".tms";
select -ne :hardwareRenderingGlobals;
	setAttr -av -k on ".cch";
	setAttr -k on ".fzn";
	setAttr -av -k on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -k on ".rm";
	setAttr -k on ".lm";
	setAttr ".otfna" -type "stringArray" 22 "NURBS Curves" "NURBS Surfaces" "Polygons" "Subdiv Surface" "Particles" "Particle Instance" "Fluids" "Strokes" "Image Planes" "UI" "Lights" "Cameras" "Locators" "Joints" "IK Handles" "Deformers" "Motion Trails" "Components" "Hair Systems" "Follicles" "Misc. UI" "Ornaments"  ;
	setAttr ".otfva" -type "Int32Array" 22 0 1 1 1 1 1
		 1 1 1 0 0 0 0 0 0 0 0 0
		 0 0 0 0 ;
	setAttr -k on ".hom";
	setAttr -k on ".hodm";
	setAttr -k on ".xry";
	setAttr -k on ".jxr";
	setAttr -k on ".sslt";
	setAttr -k on ".cbr";
	setAttr -k on ".bbr";
	setAttr -av -k on ".mhl" 16;
	setAttr -av -k on ".hwi";
	setAttr -k on ".csvd";
	setAttr -av ".ta" 5;
	setAttr -av ".tq";
	setAttr -k on ".ts";
	setAttr -av ".etmr";
	setAttr ".tmrm" 1;
	setAttr -av ".tmr" 4096;
	setAttr -av ".aoon";
	setAttr -av ".aoam" 0.98536586761474609;
	setAttr -av ".aora";
	setAttr -k on ".aofr" 32;
	setAttr -av ".aosm";
	setAttr -av -k on ".hff";
	setAttr -av ".hfd";
	setAttr -av -k on ".hfs";
	setAttr -av ".hfe";
	setAttr -av ".hfc";
	setAttr -av -k on ".hfcr";
	setAttr -av -k on ".hfcg";
	setAttr -av -k on ".hfcb";
	setAttr -av ".hfa";
	setAttr -av ".mbe";
	setAttr -k on ".mbt";
	setAttr -av -k on ".mbsof";
	setAttr -k on ".mbsc";
	setAttr -k on ".mbc";
	setAttr -k on ".mbfa";
	setAttr -k on ".mbftb";
	setAttr -k on ".mbftg";
	setAttr -k on ".mbftr";
	setAttr -k on ".mbfta";
	setAttr -k on ".mbfe";
	setAttr -k on ".mbme";
	setAttr -k on ".mbcsx";
	setAttr -k on ".mbcsy";
	setAttr -k on ".mbasx";
	setAttr -k on ".mbasy";
	setAttr -av -k on ".blen";
	setAttr -k on ".blth";
	setAttr -k on ".blfr";
	setAttr -k on ".blfa";
	setAttr -av -k on ".blat";
	setAttr -av ".msaa" yes;
	setAttr -av ".aasc" 16;
	setAttr -k on ".aasq";
	setAttr -k on ".laa";
	setAttr -k on ".rtfm";
select -ne :renderPartition;
	setAttr -av -k on ".cch";
	setAttr -cb on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -s 2 ".st";
	setAttr -cb on ".an";
	setAttr -cb on ".pt";
select -ne :renderGlobalsList1;
	setAttr -k on ".cch";
	setAttr -cb on ".ihi";
	setAttr -k on ".nds";
	setAttr -cb on ".bnm";
select -ne :defaultShaderList1;
	setAttr -k on ".cch";
	setAttr -cb on ".ihi";
	setAttr -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -s 5 ".s";
select -ne :postProcessList1;
	setAttr -k on ".cch";
	setAttr -cb on ".ihi";
	setAttr -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -s 2 ".p";
select -ne :defaultRenderingList1;
	setAttr -av -k on ".cch";
	setAttr -k on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
select -ne :lambert1;
	setAttr ".c" -type "float3" 0.759 0.759 0.759 ;
select -ne :standardSurface1;
	setAttr ".bc" -type "float3" 0.40000001 0.40000001 0.40000001 ;
	setAttr ".sr" 0.5;
select -ne :initialShadingGroup;
	setAttr -av -k on ".cch";
	setAttr -k on ".fzn";
	setAttr -cb on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -k on ".bbx";
	setAttr -k on ".vwm";
	setAttr -k on ".tpv";
	setAttr -k on ".uit";
	setAttr -s 4 ".dsm";
	setAttr -k on ".mwc";
	setAttr -av -cb on ".an";
	setAttr -cb on ".il";
	setAttr -cb on ".vo";
	setAttr -cb on ".eo";
	setAttr -cb on ".fo";
	setAttr -cb on ".epo";
	setAttr ".ro" yes;
select -ne :initialParticleSE;
	setAttr -av -k on ".cch";
	setAttr -k on ".fzn";
	setAttr -cb on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -k on ".bbx";
	setAttr -k on ".vwm";
	setAttr -k on ".tpv";
	setAttr -k on ".uit";
	setAttr -k on ".mwc";
	setAttr -av -cb on ".an";
	setAttr -cb on ".il";
	setAttr -cb on ".vo";
	setAttr -cb on ".eo";
	setAttr -cb on ".fo";
	setAttr -cb on ".epo";
	setAttr ".ro" yes;
select -ne :defaultRenderGlobals;
	addAttr -ci true -h true -sn "dss" -ln "defaultSurfaceShader" -dt "string";
	setAttr ".ren" -type "string" "arnold";
	setAttr ".outf" 51;
	setAttr ".imfkey" -type "string" "exr";
	setAttr ".dss" -type "string" "lambert1";
select -ne :defaultResolution;
	setAttr -av -k on ".cch";
	setAttr -av -k on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -k on ".bnm";
	setAttr -av -k on ".w" 4096;
	setAttr -av -k on ".h" 4096;
	setAttr -av ".pa" 1;
	setAttr -av -k on ".al";
	setAttr -av -k on ".dar" 1;
	setAttr -av -k on ".ldar";
	setAttr -av -k on ".dpi";
	setAttr -av -k on ".off";
	setAttr -av -k on ".fld";
	setAttr -av -k on ".zsl";
	setAttr -av -k on ".isu";
	setAttr -av -k on ".pdu";
select -ne :defaultColorMgtGlobals;
	setAttr ".cme" no;
	setAttr ".cfe" yes;
	setAttr ".cfp" -type "string" "<MAYA_RESOURCES>/OCIO-configs/Maya-legacy/config.ocio";
	setAttr ".vtn" -type "string" "sRGB gamma (legacy)";
	setAttr ".vn" -type "string" "sRGB gamma";
	setAttr ".dn" -type "string" "legacy";
	setAttr ".wsn" -type "string" "scene-linear Rec 709/sRGB";
	setAttr ".ovt" no;
	setAttr ".povt" no;
	setAttr ".otn" -type "string" "sRGB gamma (legacy)";
	setAttr ".potn" -type "string" "sRGB gamma (legacy)";
select -ne :hardwareRenderGlobals;
	setAttr -av -k on ".cch";
	setAttr -av -cb on ".ihi";
	setAttr -av -k on ".nds";
	setAttr -cb on ".bnm";
	setAttr -av ".ctrs" 256;
	setAttr -av ".btrs" 512;
	setAttr -av -k off ".fbfm";
	setAttr -av -k off -cb on ".ehql";
	setAttr -av -k off -cb on ".eams";
	setAttr -av -k off -cb on ".eeaa";
	setAttr -av -k off -cb on ".engm";
	setAttr -av -k off -cb on ".mes";
	setAttr -av -k off -cb on ".emb";
	setAttr -av -k off -cb on ".mbbf";
	setAttr -av -k off -cb on ".mbs";
	setAttr -av -k off -cb on ".trm";
	setAttr -av -k off -cb on ".tshc";
	setAttr -av -k off ".enpt";
	setAttr -av -k off -cb on ".clmt";
	setAttr -av -k off -cb on ".tcov";
	setAttr -av -k off -cb on ".lith";
	setAttr -av -k off -cb on ".sobc";
	setAttr -av -k off -cb on ".cuth";
	setAttr -av -k off -cb on ".hgcd";
	setAttr -av -k off -cb on ".hgci";
	setAttr -av -k off -cb on ".mgcs";
	setAttr -av -k off -cb on ".twa";
	setAttr -av -k off -cb on ".twz";
	setAttr -av -k on ".hwcc";
	setAttr -av -k on ".hwdp";
	setAttr -av -k on ".hwql";
	setAttr -av -k on ".hwfr";
	setAttr -av -k on ".soll";
	setAttr -av -k on ".sosl";
	setAttr -av -k on ".bswa";
	setAttr -av -k on ".shml";
	setAttr -av -k on ".hwel";
connectAttr "Bolt_12_BShape.iog" ":initialShadingGroup.dsm" -na;
// End of Bolt_12_B.ma
