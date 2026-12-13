//
// MyQ - coada (buffer-ul) unui utilizator. Doar STOCHEAZA pachetele primite
// de la generator. Pachetele pleaca spre sink doar la comanda scheduler-ului.
// Dupa orice schimbare, coada trimite scheduler-ului lungimea ei (mesaj qInfo).
//
simple MyQ
{
    parameters:
        @display("i=block/queue;q=queue");
        @signal[qlen](type="long");
        @statistic[qlen](title="queue length"; record=vector,timeavg,max; interpolationmode=sample-hold);
    gates:
        input rxScheduling;   // comenzi de la scheduler
        input rxPackets;      // pachete de la generator
        output txPackets;     // pachete spre sink
        output txInfo;        // lungimea cozii spre scheduler
}
