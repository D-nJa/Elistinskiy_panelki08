# New IDs are appended only. Never sort the stored model array.
stock='''LADA|ВАЗ-2102|ВАЗ-2103|ВАЗ-2104|ВАЗ-2105|ВАЗ-2108|ВАЗ-21099|ВАЗ-2110|ВАЗ-2111|ВАЗ-2112|ВАЗ-2113|ВАЗ-2115|Ока|Калина Спорт|Гранта Спорт|Приора 2|Приора Купе|Ларгус Кросс|Веста Кросс|XRAY|Аура
Toyota|Corolla|Mark II|Chaser|Crown|RAV4|Highlander|Land Cruiser 100|Land Cruiser 200|Land Cruiser 300|Supra A80
BMW|318i E36|E34 525i|E39 530i|X3|X5 E53|X6|M3|M4|M8|XM
Mercedes|190E|W124|W210|W140|C63 AMG|E63 AMG|S500|GLS 600|G63 AMG|AMG GT
Audi|80|100|A3|A4|A6|A8|Q7|RS7|R8
Lexus|IS 250|GS 350|ES 350|RX 350|GX 460|LX 570|LX 600
Nissan|Almera|Primera|Teana|Qashqai|X-Trail|Patrol|Silvia S15|GT-R R35
Honda|Fit|Accord|CR-V|Integra|S2000|NSX
Kia|Spectra|Ceed|Cerato|Optima|Sportage|K5|Stinger
Hyundai|Accent|Elantra|Sonata|Tucson|Santa Fe|Palisade
Volkswagen|Golf|Jetta|Passat|Tiguan|Touareg
Renault|Logan|Sandero|Duster|Megane|Arkana
УАЗ|Буханка|Хантер|Пикап
ГАЗ|Газель|Соболь|Чайка'''
def extend(models,prices,bonus):
 for line in stock.splitlines():
  brand,*names=line.split('|');factor=4 if brand in ('Mercedes','BMW','Audi','Lexus') else 1
  for j,name in enumerate(names):
   price=(1100+350*j+65*j*j if brand=='LADA' else (13000+4200*j*(j+1))*factor)
   models.append(brand+' '+name);prices.append(price);bonus.append(min(850,25+int(price**.5*.7)))
