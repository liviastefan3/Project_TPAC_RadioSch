import User;
import Sink;
import Scheduler;

//
// Reteaua: un scheduler, usersCount utilizatori si un sink.
//
network RadioSch2
{
    parameters:
        int usersCount = default(4);
        @display("bgb=500,400");

    submodules:
        scheduler: Scheduler {
            gateSize = parent.usersCount;
            @display("p=80,200");
        }
        user[usersCount]: User {
            @display("p=250,60,col,80");
        }
        sink: Sink {
            gateSize = parent.usersCount;
            @display("p=420,200");
        }

    connections:
        for i = 0..usersCount - 1 {
            scheduler.txScheduling[i] --> user[i].rxScheduling;
            user[i].txPackets --> sink.rxPackets[i];
            user[i].txInfo --> scheduler.rxInfo[i];
        }
}
