select probe.log('001 ' || :'APPROLE' || ' ' || (:'DBDESTDB' = current_database())::text || ' [' || :'DBENVIRONMENT' || ']');
