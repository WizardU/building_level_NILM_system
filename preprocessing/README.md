{\rtf1\ansi\ansicpg936\cocoartf2870
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;\f1\fnil\fcharset0 HelveticaNeue;}
{\colortbl;\red255\green255\blue255;\red0\green0\blue0;}
{\*\expandedcolortbl;;\cssrgb\c0\c0\c0;}
\paperw11900\paperh16840\margl1440\margr1440\vieww23780\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 # Data Preprocessing & Visualization\
\
\uc0\u26412 \u30446 \u24405 \u21253 \u21547 \u38750 \u20405 \u20837 \u24335 \u36127 \u33655 \u30417 \u27979 \u65288 NILM\u65289 \u39033 \u30446 \u20013 \u22235 \u20010 \u20844 \u24320 \u25968 \u25454 \u38598 \u65288 **PLAID\u12289 REDD\u12289 UK-DALE\u12289 WHITED**\u65289 \u30340 \u25968 \u25454 \u39044 \u22788 \u29702 \u19982 \u21487 \u35270 \u21270 \u33050 \u26412 \u12290 \
\
\uc0\u30001 \u20110 \u21407 \u22987 \u25968 \u25454 \u38598 \u21450 \u39044 \u22788 \u29702 \u29983 \u25104 \u30340 \u20013 \u38388 \u25991 \u20214 \u65288 `.h5` / `.npz` \u31561 \u65289 \u20307 \u31215 \u36739 \u22823 \u65292 **\u22343 \u26410 \u19978 \u20256 \u33267  GitHub \u20179 \u24211 **\u12290 \u36816 \u34892 \u33050 \u26412 \u21069 \u65292 \u35831 \u20808 \u19979 \u36733 \u21407 \u22987 \u25968 \u25454 \u65292 \u24182 \u20005 \u26684 \u25353 \u29031 \u19979 \u26041 \u30446 \u24405 \u32467 \u26500 \u25918 \u20837 \u23545 \u24212 \u25968 \u25454 \u38598 \u30340 \u25991 \u20214 \u22841 \u20013 \u12290 \
\
---\
\
## 1. \uc0\u25968 \u25454 \u23384 \u25918 \u19982 \u30446 \u24405 \u32467 \u26500 \
\
\uc0\u35831 \u23558 \u19979 \u36733 \u24182 \u35299 \u21387 \u21518 \u30340 \u21407 \u22987 \u25968 \u25454 \u25918 \u20837 \u23545 \u24212 \u23376 \u30446 \u24405 \u30340 \u25351 \u23450 \u20301 \u32622 \u65288 \u26631 \u27880  `[\u38656 \u25163 \u21160 \u25918 \u20837 ]` \u30340 \u37096 \u20998 \u65289 \u65307 \u36816 \u34892 \u39044 \u22788 \u29702 \u33050 \u26412 \u21518 \u65292 \u31243 \u24207 \u20250 \u33258 \u21160 \u22312 \u21516 \u32423 \u29983 \u25104 \u26631 \u27880  `[\u33258 \u21160 \u29983 \u25104 ]` \u30340 \u36755 \u20986 \u30446 \u24405 \u65306 \
\
```text\
preprocessing/\
\uc0\u9500 \u9472 \u9472  PLAID/\
\uc0\u9474    \u9500 \u9472 \u9472  data/                       # [\u38656 \u25163 \u21160 \u25918 \u20837 ] PLAID \u21407 \u22987 \u25968 \u25454 \u25991 \u20214 \u22841 \
\uc0\u9474    \u9500 \u9472 \u9472  processed_data/             # [\u33258 \u21160 \u29983 \u25104 ] PLAID \u39044 \u22788 \u29702 \u32467 \u26524 \
\uc0\u9474    \u9500 \u9472 \u9472  preprocess_plaid.py         # \u25968 \u25454 \u28165 \u27927 \u19982 \u39044 \u22788 \u29702 \u33050 \u26412 \
\uc0\u9474    \u9492 \u9472 \u9472  plot_plaid_real.py          # \u25968 \u25454 \u21487 \u35270 \u21270 \u33050 \u26412 \
\uc0\u9474 \
\uc0\u9500 \u9472 \u9472  REDD/\
\uc0\u9474    \u9500 \u9472 \u9472  redd.h5                     # [\u38656 \u25163 \u21160 \u25918 \u20837 ] REDD \u21407 \u22987  HDF5 \u25991 \u20214  (\u32422  401 MB)\
\uc0\u9474    \u9500 \u9472 \u9472  processeddata-redd/         # [\u33258 \u21160 \u29983 \u25104 ] REDD \u39044 \u22788 \u29702 \u32467 \u26524 \
\uc0\u9474    \u9500 \u9472 \u9472  preprocess_redd.py          # \u25968 \u25454 \u28165 \u27927 \u19982 \u39044 \u22788 \u29702 \u33050 \u26412 \
\uc0\u9474    \u9492 \u9472 \u9472  visualize_preprocessing.py  # \u25968 \u25454 \u21487 \u35270 \u21270 \u33050 \u26412 \
\uc0\u9474 \
\uc0\u9500 \u9472 \u9472  UKDALE/\
\uc0\u9474    \u9500 \u9472 \u9472  ukdale.h5                   # [\u38656 \u25163 \u21160 \u25918 \u20837 ] UK-DALE \u21407 \u22987  HDF5 \u25991 \u20214  (\u32422  3.35 GB)\
\uc0\u9474    \u9500 \u9472 \u9472  processeddata-ukdale/       # [\u33258 \u21160 \u29983 \u25104 ] UK-DALE \u39044 \u22788 \u29702 \u32467 \u26524 \
\uc0\u9474    \u9500 \u9472 \u9472  preprocess_ukdale.py        # \u25968 \u25454 \u28165 \u27927 \u19982 \u39044 \u22788 \u29702 \u33050 \u26412 \
\uc0\u9474    \u9492 \u9472 \u9472  visualize_ukdale.py         # \u25968 \u25454 \u21487 \u35270 \u21270 \u33050 \u26412 \
\uc0\u9474 \
\uc0\u9492 \u9472 \u9472  WHITED/\
    \uc0\u9500 \u9472 \u9472  DATEN/                      # [\u38656 \u25163 \u21160 \u25918 \u20837 ] WHITED \u21407 \u22987 \u25968 \u25454 \u25991 \u20214 \u22841 \
    \uc0\u9500 \u9472 \u9472  whited_processed_data/      # [\u33258 \u21160 \u29983 \u25104 ] \u21547  whited_dataset.npz\u12289 label_mapping.json \u21450 \u21487 \u35270 \u21270 \u22270 \u34920 \
    \uc0\u9500 \u9472 \u9472  preprocess_whited.py        # \u25968 \u25454 \u28165 \u27927 \u19982 \u39044 \u22788 \u29702 \u33050 \u26412 \
    \uc0\u9500 \u9472 \u9472  plot_whited.py              # \u22522 \u30784 \u27874 \u24418 \u21487 \u35270 \u21270 \u33050 \u26412 \
    \uc0\u9492 \u9472 \u9472  plot_whited_features.py     # V-I \u36712 \u36857 \u19982 \u30636 \u24577 \u29305 \u24449 \u21487 \u35270 \u21270 \u33050 \u26412 \
\
##2.\uc0\u21407 \u22987 \u25968 \u25454 \u33719 \u21462 \
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\pardirnatural\partightenfactor0

\f1 \cf0 \uc0\u25968 \u25454 \u38598 	\u38656 \u25918 \u20837 \u30340 \u25991 \u20214  / \u25991 \u20214 \u22841 \u21517 	                \u30446 \u26631 \u23384 \u25918 \u36335 \u24452 	                                       \u33719 \u21462 \u26041 \u24335 \
PLAID	        data/                                  preprocessing/PLAID/data                  https://github.com/jingkungao/PLAID\
REDD	       redd.h5	                         preprocessing/REDD/redd.h5             https://github.com/inesylla/energy-disaggregation-DL\
UK-DALE	      ukdale.h5	                         preprocessing/UKDALE/ukdale.h5     https://ukerc.rl.ac.uk/cgi-bin/dataDiscover.pl?Action=detail&dataid=7d78f943-f9fe-413b-af52-1816f9d968b0\
WHITED	       DATEN/	                         preprocessing/WHITED/DATEN           https://www.cs.cit.tum.de/dis/resources/whited/\
\
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\partightenfactor0
\cf2 \dn2 ##3. \uc0\u29615 \u22659 \u20381 \u36182 \cf0 \up0 \
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\partightenfactor0
\cf2 \up2 \uc0\u24314 \u35758 \u20351 \u29992  Python 3.8+\u65292 \u23433 \u35013 \u22522 \u30784 \u25968 \u25454 \u22788 \u29702 \u19982 \u32472 \u22270 \u20381 \u36182 \u65306 \
pip install numpy pandas matplotlib h5py scipy\
\
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\partightenfactor0
\cf2 \dn2 ##4. \uc0\u36816 \u34892 \u27493 \u39588 (MacOS\u20026 \u20363 \u65289 \cf0 \up0 \
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\partightenfactor0
\cf2 \up2 \uc0\u35831 \u20808  cd \u36827 \u20837 \u23545 \u24212 \u25968 \u25454 \u38598 \u30340 \u23376 \u30446 \u24405 \u21518 \u20877 \u36816 \u34892 \u33050 \u26412 \u65288 \u30830 \u20445 \u30456 \u23545 \u36335 \u24452 \u27491 \u30830 \u35299 \u26512 \u65289 \u65306 \
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\partightenfactor0
\cf2 \up1 PLAID:\
cd PLAID\
python preprocess_plaid.py\
python plot_plaid_real.py\
\
REDD:\
cd REDD\
python preprocess_redd.py\
python visualize_preprocessing.py\
\
UK-DALE:\
cd UKDALE\
python preprocess_ukdale.py\
python visualize_ukdale.py\
\
WHITED:\
cd WHITED\
python preprocess_whited.py\
python plot_whited.py\
python plot_whited_features.py\
\pard\tx560\tx1120\tx1680\tx2240\tx2800\tx3360\tx3920\tx4480\tx5040\tx5600\tx6160\tx6720\partightenfactor0
\cf0 \up0 \
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0 \cf0 \
\
\
\
\
\
}