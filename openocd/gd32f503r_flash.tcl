set GD32F503_FMC_BASE  0x40022000
set GD32F503_FMC_KEY0  [expr {$GD32F503_FMC_BASE + 0x04}]
set GD32F503_FMC_STAT0 [expr {$GD32F503_FMC_BASE + 0x0c}]
set GD32F503_FMC_CTL0  [expr {$GD32F503_FMC_BASE + 0x10}]
set GD32F503_FMC_ADDR0 [expr {$GD32F503_FMC_BASE + 0x14}]

set GD32F503_STAT_BUSY  0x01
set GD32F503_STAT_PGERR 0x04
set GD32F503_STAT_WPERR 0x10
set GD32F503_STAT_ENDF  0x20
set GD32F503_STAT_CLEAR 0x34

set GD32F503_CTL_PG    0x01
set GD32F503_CTL_PER   0x02
set GD32F503_CTL_START 0x40
set GD32F503_CTL_LK    0x80

proc gd32f503_wait_ready {} {
    global GD32F503_FMC_STAT0 GD32F503_STAT_BUSY GD32F503_STAT_PGERR GD32F503_STAT_WPERR

    set timeout 200000
    while {$timeout > 0} {
        set stat [mrw $GD32F503_FMC_STAT0]
        if {($stat & $GD32F503_STAT_BUSY) == 0} {
            if {($stat & ($GD32F503_STAT_PGERR | $GD32F503_STAT_WPERR)) != 0} {
                error [format "GD32F503 FMC error, STAT0=0x%08x" $stat]
            }
            return
        }
        incr timeout -1
    }

    error "GD32F503 FMC timeout waiting for BUSY=0"
}

proc gd32f503_unlock {} {
    global GD32F503_FMC_KEY0 GD32F503_FMC_CTL0 GD32F503_FMC_STAT0
    global GD32F503_CTL_LK GD32F503_STAT_CLEAR

    gd32f503_wait_ready
    if {([mrw $GD32F503_FMC_CTL0] & $GD32F503_CTL_LK) != 0} {
        mww $GD32F503_FMC_KEY0 0x45670123
        mww $GD32F503_FMC_KEY0 0xcdef89ab
    }
    mww $GD32F503_FMC_STAT0 $GD32F503_STAT_CLEAR
}

proc gd32f503_erase_page {addr} {
    global GD32F503_FMC_STAT0 GD32F503_FMC_CTL0 GD32F503_FMC_ADDR0
    global GD32F503_CTL_PER GD32F503_CTL_START GD32F503_STAT_CLEAR

    gd32f503_wait_ready
    mww $GD32F503_FMC_STAT0 $GD32F503_STAT_CLEAR
    mww $GD32F503_FMC_CTL0 $GD32F503_CTL_PER
    mww $GD32F503_FMC_ADDR0 $addr
    mww $GD32F503_FMC_CTL0 [expr {$GD32F503_CTL_PER | $GD32F503_CTL_START}]
    gd32f503_wait_ready
    mww $GD32F503_FMC_CTL0 0
}

proc gd32f503_program_word {addr word} {
    global GD32F503_FMC_STAT0 GD32F503_FMC_CTL0
    global GD32F503_CTL_PG GD32F503_STAT_CLEAR

    gd32f503_wait_ready
    mww $GD32F503_FMC_STAT0 $GD32F503_STAT_CLEAR
    mww $GD32F503_FMC_CTL0 $GD32F503_CTL_PG
    mww $addr $word
    gd32f503_wait_ready
    mww $GD32F503_FMC_CTL0 0
}

proc gd32f503_program_bin {filename len {base 0x08000000}} {
    set sram_base 0x20000000
    set padded_len [expr {(($len + 3) / 4) * 4}]
    set page_size 2048
    set erase_len [expr {(($padded_len + $page_size - 1) / $page_size) * $page_size}]

    echo [format "GD32F503 direct flash: %s, %d bytes at 0x%08x" $filename $len $base]
    load_image $filename $sram_base bin

    gd32f503_unlock

    for {set off 0} {$off < $erase_len} {incr off $page_size} {
        set addr [expr {$base + $off}]
        echo [format "erase page 0x%08x" $addr]
        gd32f503_erase_page $addr
    }

    for {set off 0} {$off < $padded_len} {incr off 4} {
        if {[expr {$off + 4}] <= $len} {
            set word [mrw [expr {$sram_base + $off}]]
        } else {
            set word 0xffffffff
            for {set i 0} {$i < 4} {incr i} {
                if {[expr {$off + $i}] < $len} {
                    set byte [expr {[mrw [expr {$sram_base + $off + $i}]] & 0xff}]
                    set word [expr {($word & ~(0xff << ($i * 8))) | ($byte << ($i * 8))}]
                }
            }
        }
        gd32f503_program_word [expr {$base + $off}] $word
    }

    verify_image $filename $base bin
    echo "GD32F503 direct flash: verify OK"
}
