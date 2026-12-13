//
// Source (generatorul) - genereaza pachete de date (job-uri) cu timp
// intre sosiri distribuit exponential. Pachetele merg in coada (MyQ).
//
simple Source
{
    parameters:
        // Incarcarea retelei dorita (0.5 = 50%, 0.9 = 90%, 1.2 = suprasarcina).
        // Din ea se calculeaza automat timpul mediu intre doua generari (sendIaTime).
        double networkLoad = default(0.5);
        // Cate pachete genereaza sursa la un moment de generare.
        int nrPackets = default(1);
        // Lungimea unui pachet, in blocuri radio (1 pachet = 1 canal radio).
        int packetLength = default(1);
        // Momentul la care sursa opreste simularea (cu endSimulation()).
        double simDuration @unit(s) = default(10s);
        @display("i=block/source");
    gates:
        output txPackets;
}
