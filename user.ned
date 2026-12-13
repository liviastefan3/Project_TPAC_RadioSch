import MyQ;
import Source;

//
// Un utilizator = generator (Source) + coada (MyQ).
//
module User
{
    parameters:
        @display("i=block/user;bgb=250,120");

    gates:
        output txPackets;
        output txInfo;
        input rxScheduling;

    submodules:
        generator: Source {
            @display("p=50,60");
        }
        myqq: MyQ {
            @display("p=180,60");
        }

    connections:
        rxScheduling --> myqq.rxScheduling;
        generator.txPackets --> myqq.rxPackets;
        myqq.txPackets --> txPackets;
        myqq.txInfo --> txInfo;
}
