-- Mini-dump w formacie mysqldump (Słowosieć 4.5) do testów budowa/slowosiec.py
LOCK TABLES `emotion` WRITE;
INSERT INTO `emotion` VALUES (1,100,'radość',NULL);
UNLOCK TABLES;
INSERT INTO `lexicalunit` VALUES (100,'napój',5,2,10,0,0,'##K: og. ##D: płyn przeznaczony do picia. [##P: Moim ulubionym napojem jest herbata.] {##L: http://pl.wikipedia.org}',1,1,'x',NULL,0),(101,'alkohol',5,2,0,0,0,'##K: og. ##D: napój zawierający etanol. [##P: Nie znam się.]',1,1,'x',NULL,0),(102,'wódka',5,2,0,0,0,'##K: og. ##D: mocny alkohol.',1,1,'x',NULL,0);
INSERT INTO `lexicalunit` VALUES (103,'woda',5,2,0,0,0,'',1,1,'x',NULL,0),(104,'sok',5,2,0,0,0,NULL,1,1,'x',NULL,0),(105,'miasto',5,2,0,0,0,'##K: og. ##D: . [##P: ]',1,1,'x',NULL,0),(106,'Warszawa',5,2,0,0,0,'',3,1,'x',NULL,0);
INSERT INTO `lexicalunit` VALUES (107,'kasa',5,2,0,0,0,'##K: posp. ##D: pieniądze, \'kasa\', to, czym się płaci (np. hajs). [##P: Przeleję ci kasę.]',1,1,'x',NULL,0),(108,'hajs',5,2,0,0,0,'',1,1,'x',NULL,0),(109,'forsa',5,2,0,0,0,'',1,1,'x',NULL,0),(110,'pić',5,1,0,0,0,'##D: wlewać płyn do ust.',1,1,'x',NULL,0),(111,'gin',5,2,0,0,0,'',1,1,'x',NULL,0),(112,'drink',5,6,0,0,0,'',1,1,'x',NULL,0);
INSERT INTO `synset` VALUES (5268,1,'',0,0,'','x','(napój 1* (jedz) [jedz] | )',NULL),(7634,1,'brak danych',0,0,'','x','(alkohol 1)',NULL),(200,1,'',0,0,'','x','(wódka 1)',NULL),(201,1,'',0,0,'','x','(woda 1)',NULL),(202,1,'',0,0,'','x','(sok 1)',NULL);
INSERT INTO `synset` VALUES (4844,1,'duży, gęsto zabudowany teren',0,0,'','x','(miasto 1)',NULL),(39237,1,'brak danych',0,0,'','x','(Warszawa 3)',NULL),(7071729,1,'',0,0,'','x','(kasa 1)',NULL),(300,1,'',0,0,'','x','(pić 1)',NULL),(301,1,'',0,0,'','x','(gin 1)',NULL),(302,1,'',0,0,'','x','(drink 1)',NULL);
INSERT INTO `unitandsynset` VALUES (100,5268,0),(101,7634,0),(102,200,0),(103,201,0),(104,202,0),(105,4844,0),(106,39237,0),(109,7071729,2),(107,7071729,0),(108,7071729,1),(110,300,0),(111,301,0),(112,302,0);
INSERT INTO `synsetrelation` VALUES (7634,5268,10,1,'x'),(5268,7634,11,1,'x'),(200,7634,10,1,'x'),(201,5268,10,1,'x'),(202,5268,10,1,'x');
INSERT INTO `synsetrelation` VALUES (39237,4844,106,1,'x'),(4844,39237,107,1,'x'),(301,7634,10,0,'x'),(300,5268,10,1,'x'),(302,5268,10,1,'x'),(200,201,60,1,'x');
INSERT INTO `lexicalunit` VALUES (113,'Kraków',5,2,0,0,0,'',1,1,'x',NULL,0);
INSERT INTO `synset` VALUES (39238,1,'',0,0,'','x','(Kraków 1)',NULL);
INSERT INTO `unitandsynset` VALUES (113,39238,0);
INSERT INTO `synsetrelation` VALUES (39238,4844,106,1,'x');
