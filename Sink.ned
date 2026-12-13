//
// Sink - colecteaza pachetele de la toti utilizatorii, masoara durata lor
// de viata (lifetime = momentul sosirii - momentul crearii) si le sterge.
//
simple Sink
{
    parameters:
        int gateSize;
        @display("i=block/sink");
        @signal[lifetime](type="simtime_t");
        @statistic[lifetime](title="lifetime of arrived packets (all users)"; unit=s; record=vector,mean,min,max,histogram; interpolationmode=none);
    gates:
        input rxPackets[gateSize];
}
