"""TradingView sektör adları (İngilizce `industry`) → Türkçe. Bilinmeyen ad olduğu gibi yazılır."""
TR = {
    'Advertising/Marketing Services': 'Reklam / pazarlama', 'Aerospace & Defense': 'Havacılık ve savunma', 'Agricultural Commodities/Milling': 'Tarım ürünleri', 'Air Freight/Couriers': 'Hava kargo / kurye',
    'Airlines': 'Havayolu', 'Alternative Power Generation': 'Yenilenebilir enerji', 'Aluminum': 'Alüminyum', 'Apparel/Footwear': 'Giyim / ayakkabı', 'Apparel/Footwear Retail': 'Giyim mağazası', 'Auto Parts: OEM': 'Oto parçası',
    'Automotive Aftermarket': 'Oto yedek parça', 'Beverages: Non-Alcoholic': 'Alkolsüz içecek', 'Biotechnology': 'Biyoteknoloji', 'Broadcasting': 'Yayıncılık', 'Building Products': 'Yapı ürünleri', 'Cable/Satellite TV': 'Kablo / uydu TV',
    'Casinos/Gaming': 'Kumarhane / bahis', 'Chemicals: Agricultural': 'Gübre / tarım kimyası', 'Chemicals: Major Diversified': 'Kimya', 'Chemicals: Specialty': 'Özel kimya', 'Coal': 'Kömür', 'Commercial Printing/Forms': 'Baskı',
    'Computer Communications': 'Ağ donanımı', 'Computer Peripherals': 'Bilgisayar çevre birimi', 'Computer Processing Hardware': 'Bilgisayar donanımı', 'Construction Materials': 'İnşaat malzemesi', 'Containers/Packaging': 'Ambalaj',
    'Contract Drilling': 'Petrol sondajı', 'Data Processing Services': 'Veri işleme', 'Department Stores': 'Büyük mağaza', 'Discount Stores': 'İndirim mağazası', 'Drugstore Chains': 'Eczane zinciri', 'Electric Utilities': 'Elektrik dağıtım / üretim',
    'Electrical Products': 'Elektrikli ürün', 'Electronic Components': 'Elektronik parça', 'Electronic Equipment/Instruments': 'Elektronik cihaz', 'Electronic Production Equipment': 'Çip üretim ekipmanı', 'Electronics Distributors': 'Elektronik toptan',
    'Electronics/Appliance Stores': 'Elektronik mağazası', 'Electronics/Appliances': 'Tüketici elektroniği', 'Engineering & Construction': 'Mühendislik / inşaat', 'Environmental Services': 'Çevre hizmetleri', 'Finance/Rental/Leasing': 'Kredi / kiralama',
    'Financial Conglomerates': 'Finans holdingi', 'Financial Publishing/Services': 'Finans verisi', 'Food Distributors': 'Gıda toptan', 'Food Retail': 'Market', 'Food: Major Diversified': 'Gıda', 'Food: Meat/Fish/Dairy': 'Et / balık / süt',
    'Food: Specialty/Candy': 'Özel gıda / şekerleme', 'Forest Products': 'Orman ürünleri', 'Gas Distributors': 'Doğal gaz dağıtım', 'Home Furnishings': 'Ev eşyası', 'Home Improvement Chains': 'Yapı market', 'Homebuilding': 'Konut inşaatı',
    'Hospital/Nursing Management': 'Hastane işletmesi', 'Hotels/Resorts/Cruise lines': 'Otel / kruvaziyer', 'Household/Personal Care': 'Kozmetik / kişisel bakım', 'Industrial Conglomerates': 'Sanayi holdingi', 'Industrial Machinery': 'Sanayi makinesi',
    'Industrial Specialties': 'Sanayi ürünü', 'Information Technology Services': 'BT hizmetleri', 'Insurance Brokers/Services': 'Sigorta aracılığı', 'Integrated Oil': 'Petrol (entegre)', 'Internet Retail': 'İnternet perakende',
    'Internet Software/Services': 'İnternet yazılımı', 'Investment Banks/Brokers': 'Aracı kurum / borsa', 'Investment Managers': 'Varlık yönetimi', 'Investment Trusts/Mutual Funds': 'Yatırım fonu', 'Life/Health Insurance': 'Hayat / sağlık sigortası',
    'Major Telecommunications': 'Telekom', 'Managed Health Care': 'Sağlık sigortası', 'Marine Shipping': 'Deniz taşımacılığı', 'Media Conglomerates': 'Medya holdingi', 'Medical Distributors': 'Tıbbi ürün toptan', 'Medical Specialties': 'Tıbbi cihaz',
    'Medical/Nursing Services': 'Sağlık hizmeti', 'Metal Fabrication': 'Metal işleme', 'Miscellaneous Commercial Services': 'Ticari hizmet / ödeme', 'Miscellaneous Manufacturing': 'Çeşitli imalat', 'Motor Vehicles': 'Otomotiv',
    'Movies/Entertainment': 'Eğlence', 'Multi-Line Insurance': 'Sigorta', 'Office Equipment/Supplies': 'Ofis ekipmanı', 'Oil & Gas Pipelines': 'Petrol / gaz boru hattı', 'Oil & Gas Production': 'Petrol / gaz üretimi', 'Oil Refining/Marketing': 'Petrol rafinerisi',
    'Oilfield Services/Equipment': 'Petrol sahası hizmeti', 'Other Consumer Services': 'Tüketici hizmeti', 'Other Metals/Minerals': 'Diğer maden', 'Other Transportation': 'Taşımacılık', 'Packaged Software': 'Yazılım', 'Personnel Services': 'İnsan kaynakları',
    'Pharmaceuticals: Generic': 'İlaç (jenerik)', 'Pharmaceuticals: Major': 'İlaç', 'Pharmaceuticals: Other': 'İlaç', 'Precious Metals': 'Altın / gümüş madeni', 'Property/Casualty Insurance': 'Mal / kaza sigortası', 'Publishing: Books/Magazines': 'Kitap / dergi',
    'Publishing: Newspapers': 'Gazete', 'Pulp & Paper': 'Kâğıt', 'Railroads': 'Demiryolu', 'Real Estate Development': 'Gayrimenkul geliştirme', 'Real Estate Investment Trusts': 'Gayrimenkul yatırım ortaklığı', 'Recreational Products': 'Eğlence / oyun ürünü',
    'Restaurants': 'Restoran', 'Semiconductors': 'Yarı iletken', 'Services to the Health Industry': 'Sağlık sektörüne hizmet', 'Specialty Insurance': 'Özel sigorta', 'Specialty Stores': 'Özel ürün mağazası', 'Specialty Telecommunications': 'Özel telekom',
    'Steel': 'Çelik', 'Telecommunications Equipment': 'Telekom ekipmanı', 'Tobacco': 'Tütün', 'Tools & Hardware': 'El aletleri', 'Trucking': 'Kara taşımacılığı', 'Trucks/Construction/Farm Machinery': 'İş makinesi / kamyon', 'Water Utilities': 'Su dağıtım',
    'Wholesale Distributors': 'Toptan dağıtım', 'Wireless Telecommunications': 'Kablosuz telekom',
}


def tr(ad): return TR.get(ad, ad or '—')
