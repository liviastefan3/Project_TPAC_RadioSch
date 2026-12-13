//
// Scheduler WRR - lucreaza periodic, cu perioada Tc (schedulingPeriod).
// La fiecare ciclu imparte cele B canale radio (nrChannels) intre utilizatori
// si trimite fiecarui utilizator cate blocuri (pachete) are voie sa trimita.
//
simple Scheduler
{
    parameters:
        double schedulingPeriod @unit(ms) = default(1ms);  // Tc (LTE: 1ms, GPRS: 20ms)
        int nrChannels = default(10);                       // B (GPRS: 8, LTE: 20..30)
        // ponderile W[i], separate prin spatiu, cate una pentru fiecare user.
        // Daca sunt mai putine decat userii, ultima se repeta.
        string weights = default("1");
        int gateSize;
        @display("i=block/dispatch");
        @signal[usedChannels](type="long");
        @statistic[usedChannels](title="channels used per cycle"; record=mean,vector?; interpolationmode=none);
    gates:
        output txScheduling[gateSize];
        input rxInfo[gateSize];
}
