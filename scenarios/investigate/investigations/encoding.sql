-- debee:investigation Encoding
-- debee:param who = Žluťoučký
-- debee:step czech
select :'who' as who, :'who' = U&'\017Dlu\0165ou\010Dk\00FD' as same, 'Kůň' = U&'K\016F\0148' as literal_same;
